"""
LangGraph node functions for plant coordinator workflow
"""
import numpy as np
import logging
from typing import Dict, Any
from decimal import Decimal
import json

from agents.plant_coordinator.state import PlantSelectionState
from database.queries import PlantQueries
from ml.models import ml_service
from llm.openai_client import openai_client  # ✅ NEW

from agents.plant_coordinator.tools import PlantScoringTools

logger = logging.getLogger(__name__)


# ✅ HELPER FUNCTIONS
def convert_to_python_types(obj):
    """Convert numpy/Decimal types to native Python types"""
    if isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, Decimal):
        return float(obj)
    elif isinstance(obj, dict):
        return {k: convert_to_python_types(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_to_python_types(item) for item in obj]
    return obj


def safe_float(value, default=0.0):
    """Safely convert value to float, handling None and invalid types"""
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


class PlantCoordinatorNodes:
    """Node functions for LangGraph workflow"""
    
    def __init__(self):
        self.queries = PlantQueries()
        self.scoring_tools = PlantScoringTools()
    
    def query_available_plants(self, state: PlantSelectionState) -> PlantSelectionState:
        """
        Node 1: Query database for available plants
        """
        logger.info("🔍 Querying available plants...")
        
        order = state['order']
        
        plants = self.queries.get_available_plants(
            destination_port=order.get('destination_port', 'PORT09'),
            mode=order.get('mode', 'TRUCK'),
            weight=order.get('weight', 100)
        )
        
        # ✅ Convert Decimal types to float
        plants = [convert_to_python_types(plant) for plant in plants]
        
        state['available_plants'] = plants
        
        if not plants:
            state['errors'].append("No available plants found")
            logger.error("❌ No plants available")
        else:
            logger.info(f"✅ Found {len(plants)} available plants")
        
        return state
    
    def ml_predict(self, state: PlantSelectionState) -> PlantSelectionState:
        """
        Node 2: Get ML model predictions
        """
        logger.info("🤖 Running ML predictions...")
        
        order = state['order']
        plants = state['available_plants']
        
        if not plants:
            return state
        
        try:
            # Get ML scores for each plant
            ml_scores, ml_confidences = ml_service.predict_plant_scores(order, plants)
            
            # ✅ Convert numpy types to Python float
            state['ml_scores'] = [float(x) for x in ml_scores]
            state['ml_confidences'] = [float(x) for x in ml_confidences]
            
            # Get detailed predictions (cost, TPT, delay risk)
            predictions = {
                'predicted_costs': [],
                'predicted_tpts': [],
                'delay_risks': []
            }
            
            for plant in plants:
                cost = float(ml_service.predict_cost(order, plant))
                tpt = float(ml_service.predict_tpt(order, plant))
                delay_risk = float(ml_service.predict_delay_risk(order, plant))
                
                predictions['predicted_costs'].append(cost)
                predictions['predicted_tpts'].append(tpt)
                predictions['delay_risks'].append(delay_risk)
            
            state['ml_predictions'] = predictions
            
            logger.info(f"✅ ML predictions complete (avg confidence: {np.mean(ml_confidences):.3f})")
            
        except Exception as e:
            logger.error(f"❌ ML prediction failed: {e}")
            state['ml_scores'] = None
            state['ml_confidences'] = None
        
        return state
    
    def rule_based_scoring(self, state: PlantSelectionState) -> PlantSelectionState:
        """
        Node 3: Calculate rule-based scores
        """
        logger.info("📊 Calculating rule-based scores...")
        
        plants = state['available_plants']
        order = state['order']
        
        try:
            rule_scores = []
            for plant in plants:
                score, breakdown = self.scoring_tools.calculate_rule_score(plant, order)
                rule_scores.append(float(score))
            
            state['rule_scores'] = rule_scores
            
            logger.info(f"✅ Rule-based scoring complete")
            
        except Exception as e:
            logger.error(f"❌ Rule scoring failed: {e}")
            state['rule_scores'] = [0.5] * len(plants)
        
        return state
    
    def combine_scores(self, state: PlantSelectionState) -> PlantSelectionState:
        """
        Node 4: Combine ML and rule-based scores
        """
        logger.info("🔀 Combining scores...")
        
        ml_scores = state['ml_scores']
        ml_confidences = state['ml_confidences']
        rule_scores = state['rule_scores']
        
        if ml_scores and ml_confidences:
            # Adaptive weighting based on ML confidence
            hybrid_scores = []
            avg_confidence = np.mean(ml_confidences)
            
            for ml_score, ml_conf, rule_score in zip(ml_scores, ml_confidences, rule_scores):
                if ml_conf > 0.70:
                    # High confidence: 70% ML, 30% rules
                    hybrid = ml_score * 0.70 + rule_score * 0.30
                    method = "ml_primary"
                elif ml_conf > 0.50:
                    # Medium confidence: 50-50
                    hybrid = ml_score * 0.50 + rule_score * 0.50
                    method = "balanced"
                else:
                    # Low confidence: 30% ML, 70% rules
                    hybrid = ml_score * 0.30 + rule_score * 0.70
                    method = "rule_primary"
                
                hybrid_scores.append(float(hybrid))
            
            state['hybrid_scores'] = hybrid_scores
            state['scoring_method'] = method
        else:
            # ML unavailable, use rules only
            state['hybrid_scores'] = rule_scores
            state['scoring_method'] = "rule_only"
        
        # Check if top 2 scores are too close
        if len(state['hybrid_scores']) >= 2:
            sorted_scores = sorted(state['hybrid_scores'], reverse=True)
            score_diff = sorted_scores[0] - sorted_scores[1]
            
            if score_diff < 0.05:  # <5% difference
                state['use_llm'] = True
                logger.info(f"⚠️ Scores too close ({score_diff:.3f}), will use LLM")
            else:
                state['use_llm'] = False
        
        logger.info(f"✅ Hybrid scores computed (method: {state['scoring_method']})")
        
        return state
    
    def should_use_llm(self, state: PlantSelectionState) -> str:
        """
        Router: Decide if LLM reasoning is needed
        """
        if state.get('use_llm', False):
            return "llm_reasoning"
        else:
            return "final_selection"
    
    def llm_reasoning(self, state: PlantSelectionState) -> PlantSelectionState:
        """
        Node 5: Use Gemini LLM for complex reasoning
        """
        logger.info("🧠 Invoking Gemini LLM...")
        
        plants = state['available_plants']
        hybrid_scores = state['hybrid_scores']
        order = state['order']
        
        # Prepare top 3 candidates for LLM
        candidates = []
        for i, plant in enumerate(plants):
            candidate = {
                'plant_code': plant.get('plant_code', 'UNKNOWN'),
                'plant_name': plant.get('plant_name', 'Unknown Plant'),
                'hybrid_score': safe_float(hybrid_scores[i], 0.5),
                'ml_score': safe_float(state['ml_scores'][i] if state['ml_scores'] else None, 0.5),
                'rule_score': safe_float(state['rule_scores'][i], 0.5),
                'utilization': safe_float(plant.get('overall_utilization'), 0.5),
                'on_time_rate': safe_float(plant.get('on_time_rate'), 0.9),
                'avg_cost': safe_float(plant.get('avg_cost'), 1000.0),
                'avg_tpt': safe_float(plant.get('avg_tpt'), 2.0)
            }
            candidates.append(candidate)
        
        # Sort by score and get top 3
        candidates = sorted(candidates, key=lambda x: x['hybrid_score'], reverse=True)[:3]
        
        try:
            # Convert order to ensure JSON serializable
            order_context = convert_to_python_types(order)
            
            llm_decision = openai_client.select_best_plant(
                candidates=candidates,
                order_context=order_context
            )
            
            state['llm_decision'] = llm_decision
            state['scoring_method'] = "llm_override"
            
            logger.info(f"✅ LLM selected: {llm_decision['selected_plant']}")
            
        except Exception as e:
            logger.error(f"❌ LLM call failed: {e}, falling back to highest score")
            state['errors'].append(f"LLM reasoning failed: {str(e)}")
            state['use_llm'] = False
        
        return state
    
    def final_selection(self, state: PlantSelectionState) -> PlantSelectionState:
        """
        Node 6: Make final plant selection
        """
        logger.info("🎯 Making final selection...")
        
        plants = state['available_plants']
        hybrid_scores = state['hybrid_scores']
        
        # If LLM was used successfully
        if state.get('llm_decision') and state.get('use_llm'):
            selected_plant_code = state['llm_decision']['selected_plant']
            selected_plant = next((p for p in plants if p['plant_code'] == selected_plant_code), None)
            
            if selected_plant:
                confidence = safe_float(state['llm_decision'].get('confidence'), 0.7)
                reasoning = state['llm_decision'].get('reasoning', 'LLM selection')
            else:
                # LLM selected invalid plant, fallback
                logger.warning("⚠️ LLM selected invalid plant, using highest score")
                best_idx = np.argmax(hybrid_scores)
                selected_plant = plants[best_idx]
                confidence = safe_float(hybrid_scores[best_idx], 0.5)
                reasoning = f"LLM override failed, selected by score: {confidence:.3f}"
        else:
            # Use highest hybrid score
            best_idx = np.argmax(hybrid_scores)
            selected_plant = plants[best_idx]
            confidence = safe_float(hybrid_scores[best_idx], 0.5)
            
            # ✅ Safely handle None values
            util = safe_float(selected_plant.get('overall_utilization'), 0.5)
            otr = safe_float(selected_plant.get('on_time_rate'), 0.9)
            
            reasoning = f"Selected {selected_plant.get('plant_code', 'UNKNOWN')} with highest hybrid score ({confidence:.3f}). "
            reasoning += f"Plant has {util:.1%} utilization, {otr:.1%} on-time rate."
        
        # Get alternatives
        sorted_indices = np.argsort(hybrid_scores)[::-1]
        alternatives = [plants[i] for i in sorted_indices[1:4]]  # Top 2-4
        
        state['selected_plant'] = selected_plant
        state['alternatives'] = alternatives
        state['confidence'] = confidence
        state['reasoning'] = reasoning
        
        logger.info(f"🏆 Final: {selected_plant.get('plant_code', 'UNKNOWN')} (confidence: {confidence:.3f})")
        
        return state
    
    def update_database(self, state: PlantSelectionState) -> PlantSelectionState:
        """
        Node 7: Persist decision to database
        """
        logger.info("💾 Updating database...")
        
        order = state['order']
        selected_plant = state['selected_plant']
        
        try:
            # Get predicted values
            plant_idx = next(i for i, p in enumerate(state['available_plants']) 
                            if p['plant_code'] == selected_plant['plant_code'])
            
            predicted_cost = None
            predicted_tpt = None
            
            if state.get('ml_predictions'):
                predicted_cost = safe_float(state['ml_predictions']['predicted_costs'][plant_idx])
                predicted_tpt = safe_float(state['ml_predictions']['predicted_tpts'][plant_idx])
            
            # Update orders table
            self.queries.update_order_plant_assignment(
                order_id=order['order_id'],
                plant_code=selected_plant['plant_code'],
                origin_port=selected_plant.get('origin_port', 'UNKNOWN'),
                reasoning=state['reasoning'],
                confidence=safe_float(state['confidence']),
                predicted_cost=predicted_cost,
                predicted_tpt=predicted_tpt
            )
            
            # Log agent decision
            alternatives_list = [
                {
                    'plant_code': p.get('plant_code', 'UNKNOWN'), 
                    'score': safe_float(state['hybrid_scores'][i])
                }
                for i, p in enumerate(state['alternatives'])
            ]
            
            self.queries.log_agent_decision(
                order_id=order['order_id'],
                decision_value=selected_plant['plant_code'],
                reasoning=state['reasoning'],
                confidence=safe_float(state['confidence']),
                alternatives=alternatives_list,
                processing_time_ms=state.get('processing_time_ms', 0),
                method=state['scoring_method']
            )
            
            # Increment plant load
            self.queries.increment_plant_load(
                plant_code=selected_plant['plant_code'],
                weight=safe_float(order.get('weight', 0))
            )
            
            logger.info("✅ Database updated successfully")
            
        except Exception as e:
            logger.error(f"❌ Database update failed: {e}")
            state['errors'].append(f"DB update error: {str(e)}")
        
        return state
