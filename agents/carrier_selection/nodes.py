import numpy as np
import logging
from typing import Dict, Any, List
from decimal import Decimal

from agents.carrier_selection.state import CarrierSelectionState
from database.queries import CarrierQueries
from ml.models import ml_service
from llm.openai_client import openai_client

logger = logging.getLogger(__name__)


def to_float(v, default=0.0):
    if v is None:
        return default
    if isinstance(v, Decimal):
        return float(v)
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


class CarrierSelectionNodes:
    def __init__(self):
        self.queries = CarrierQueries()

    def query_candidate_rates(self, state: CarrierSelectionState) -> CarrierSelectionState:
        order = state["order"]

        rates = self.queries.get_candidate_rates(
            origin_port=order["origin_port"],
            dest_port=order["destination_port"],
            mode=order["mode"],
            service_level=order["service_level"],
            weight=order["weight"],
        )
        state["candidate_rates"] = rates

        if not rates:
            state["errors"].append("No carrier rates found for this lane/weight.")
            logger.error("No candidate carrier rates found")

        return state

    def ml_predict(self, state: CarrierSelectionState) -> CarrierSelectionState:
        rates = state["candidate_rates"]
        if not rates:
            return state

        try:
            preds = ml_service.score_carriers(state["order"], rates)
            state["ml_scores"] = preds["ml_scores"]
            state["ml_predictions"] = preds
            logger.info("Carrier ML predictions computed")
        except Exception as e:
            logger.error(f"Carrier ML prediction failed: {e}")
            state["ml_scores"] = None
            state["ml_predictions"] = None

        return state

    def rule_based_scoring(self, state: CarrierSelectionState) -> CarrierSelectionState:
        rates = state["candidate_rates"]
        if not rates:
            return state

        scores: List[float] = []
        for r in rates:
            base_rate = to_float(r.get("rate"), 10.0)
            min_cost = to_float(r.get("minimum_cost"), base_rate)
            on_time = to_float(r.get("on_time_rate"), 0.9)
            tpt = to_float(r.get("tpt_day_cnt"), 2.0)

            # Normalize
            cost_score = 1.0 - min(base_rate / 5000.0, 1.0)
            min_cost_score = 1.0 - min(min_cost / 5000.0, 1.0)
            reliability_score = on_time
            tpt_score = 1.0 - min(tpt / 20.0, 1.0)

            total = (
                0.35 * cost_score +
                0.15 * min_cost_score +
                0.30 * reliability_score +
                0.20 * tpt_score
            )
            scores.append(float(total))

        state["rule_scores"] = scores
        logger.info("Carrier rule-based scores computed")
        return state

    def combine_scores(self, state: CarrierSelectionState) -> CarrierSelectionState:
        rule_scores = state["rule_scores"] or []
        ml_scores = state["ml_scores"]

        if ml_scores:
            hybrid = []
            for m, r in zip(ml_scores, rule_scores):
                # Balanced weighting; you can tune later
                h = 0.5 * float(m) + 0.5 * float(r)
                hybrid.append(h)
            state["hybrid_scores"] = hybrid
            state["scoring_method"] = "ml_rule_hybrid"
        else:
            state["hybrid_scores"] = rule_scores
            state["scoring_method"] = "rule_only"

        hs = state["hybrid_scores"] or []
        if len(hs) >= 2:
            sorted_scores = sorted(hs, reverse=True)
            diff = sorted_scores[0] - sorted_scores[1]
            state["use_llm"] = diff < 0.05
        else:
            state["use_llm"] = False

        return state

    def should_use_llm(self, state: CarrierSelectionState) -> str:
        return "llm_reasoning" if state.get("use_llm") else "final_selection"

    def llm_reasoning(self, state: CarrierSelectionState) -> CarrierSelectionState:
        rates = state["candidate_rates"]
        hs = state["hybrid_scores"] or []
        if not rates or not hs:
            return state

        candidates = []
        for i, r in enumerate(rates):
            candidates.append({
                "carrier": r["carrier"],
                "rate_id": r["rate_id"],
                "hybrid_score": float(hs[i]),
                "ml_score": float(state["ml_scores"][i]) if state.get("ml_scores") else None,
                "rule_score": float(state["rule_scores"][i]),
                "rate": to_float(r.get("rate")),
                "minimum_cost": to_float(r.get("minimum_cost")),
                "on_time_rate": to_float(r.get("on_time_rate"), 0.9),
                "tpt_day_cnt": to_float(r.get("tpt_day_cnt"), 2.0),
            })

        candidates = sorted(candidates, key=lambda x: x["hybrid_score"], reverse=True)[:3]

        try:
            decision = openai_client.select_best_plant(  # Reuse same schema
                candidates=candidates,
                order_context=state["order"],
            )
            state["llm_decision"] = decision
            state["scoring_method"] = "llm_override"
        except Exception as e:
            logger.error(f"Carrier LLM failed: {e}")
            state["errors"].append(f"Carrier LLM failed: {e}")
            state["use_llm"] = False

        return state

    def final_selection(self, state: CarrierSelectionState) -> CarrierSelectionState:
        rates = state["candidate_rates"]
        hs = state["hybrid_scores"] or []
        if not rates or not hs:
            state["errors"].append("No candidate rates to select from.")
            return state

        if state.get("llm_decision") and state.get("use_llm"):
            code = state["llm_decision"]["selected_plant"]  # field name reused
            chosen_idx = next((i for i, r in enumerate(rates) if r["carrier"] == code), 0)
        else:
            chosen_idx = int(np.argmax(hs))

        selected = rates[chosen_idx]
        confidence = float(hs[chosen_idx])

        sorted_idx = np.argsort(hs)[::-1]
        alts = [rates[i] for i in sorted_idx[1:4]]

        state["selected_rate"] = selected
        state["selected_carrier"] = selected["carrier"]
        state["confidence"] = confidence
        state["alternatives"] = alts

        state["reasoning"] = (
            f"Selected carrier {selected['carrier']} with highest hybrid score "
            f"({confidence:.3f}) for lane {selected['orig_port_cd']}→{selected['dest_port_cd']}."
        )
        return state

    def update_database(self, state: CarrierSelectionState) -> CarrierSelectionState:
        order = state["order"]
        rate = state["selected_rate"]
        if not rate:
            return state

        preds = state.get("ml_predictions") or {}
        idx = next(
            (i for i, r in enumerate(state["candidate_rates"]) if r["rate_id"] == rate["rate_id"]),
            0
        )

        pred_cost = preds.get("predicted_costs", [None])[idx] if preds else None
        pred_tpt = preds.get("predicted_tpts", [None])[idx] if preds else None

        try:
            self.queries.update_order_carrier_assignment(
                order_id=order["order_id"],
                carrier=rate["carrier"],
                rate_id=rate["rate_id"],
                predicted_cost=pred_cost,
                predicted_tpt=pred_tpt,
                reasoning=state["reasoning"],
                confidence=state["confidence"] or 0.0,
            )

            alts = [
                {"carrier": a["carrier"], "rate_id": a["rate_id"], "score": float(state["hybrid_scores"][i])}
                for i, a in enumerate(state["alternatives"] or [])
            ]

            self.queries.log_carrier_decision(
                order_id=order["order_id"],
                decision_value=rate["carrier"],
                reasoning=state["reasoning"],
                confidence=state["confidence"] or 0.0,
                alternatives=alts,
                processing_time_ms=state.get("processing_time_ms") or 0,
                method=state["scoring_method"] or "rule_only",
            )
        except Exception as e:
            logger.error(f"Carrier DB update failed: {e}")
            state["errors"].append(f"Carrier DB update failed: {e}")

        return state
