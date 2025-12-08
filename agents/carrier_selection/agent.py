import time
import logging
from typing import Dict, Any

from agents.carrier_selection.graph import compile_graph
from agents.carrier_selection.state import CarrierSelectionState

logger = logging.getLogger(__name__)


class CarrierSelectionAgent:
    def __init__(self, enable_checkpointing: bool = False):
        self.graph_app = compile_graph(checkpointer=enable_checkpointing)
        logger.info("CarrierSelectionAgent initialized")

    def select_carrier(self, order: Dict[str, Any]) -> Dict[str, Any]:
        start = time.time()

        state: CarrierSelectionState = {
            "order": order,
            "candidate_rates": [],
            "ml_scores": None,
            "ml_predictions": None,
            "rule_scores": None,
            "hybrid_scores": None,
            "scoring_method": None,
            "use_llm": False,
            "llm_decision": None,
            "selected_rate": None,
            "selected_carrier": None,
            "confidence": None,
            "reasoning": None,
            "alternatives": None,
            "processing_time_ms": None,
            "errors": [],
        }

        config = {"configurable": {"thread_id": f"carrier-{order['order_id']}"}}
        final = self.graph_app.invoke(state, config)

        final["processing_time_ms"] = int((time.time() - start) * 1000)

        if final.get("errors"):
            raise Exception(f"Carrier selection failed: {final['errors']}")

        return {
            "order_id": order["order_id"],
            "selected_carrier": final["selected_carrier"],
            "rate_id": final["selected_rate"]["rate_id"] if final["selected_rate"] else None,
            "confidence": final["confidence"],
            "reasoning": final["reasoning"],
            "scoring_method": final["scoring_method"],
            "llm_used": bool(final.get("llm_decision") and final.get("use_llm")),
            "processing_time_ms": final["processing_time_ms"],
            "ml_predictions": final.get("ml_predictions"),
            "alternatives": final.get("alternatives") or [],
        }
