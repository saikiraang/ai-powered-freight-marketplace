"""
Main Plant Coordinator Hybrid Agent
"""
import time
import logging
from typing import Dict, Any

from agents.plant_coordinator.graph import compile_graph
from agents.plant_coordinator.state import PlantSelectionState

logger = logging.getLogger(__name__)


class PlantCoordinatorHybridAgent:
    """
    LangGraph-based Plant Coordinator with ML + LLM hybrid intelligence
    """
    
    def __init__(self, enable_checkpointing: bool = False):
        """Initialize agent with compiled LangGraph"""
        self.graph_app = compile_graph(checkpointer=enable_checkpointing)
        logger.info("🤖 Plant Coordinator Hybrid Agent initialized")
    
    def select_plant(self, order: Dict[str, Any]) -> Dict[str, Any]:
        """
        Select optimal plant for order using hybrid AI workflow
        
        Args:
            order: Order dictionary with keys:
                - order_id: str
                - customer: str
                - destination_port: str
                - mode: str (AIR, TRUCK, RAIL, OCEAN)
                - service_level: str (CRF, DTD, DTP, STD)
                - weight: float
                - unit_quantity: int
        
        Returns:
            Decision dictionary with:
                - selected_plant: str
                - origin_port: str
                - confidence: float
                - reasoning: str
                - scoring_method: str
                - llm_used: bool
                - ml_predictions: dict
                - alternatives: list
                - processing_time_ms: int
        """
        
        start_time = time.time()
        
        # Initialize state
        initial_state: PlantSelectionState = {
            'order': order,
            'available_plants': [],
            'ml_scores': None,
            'ml_confidences': None,
            'ml_predictions': None,
            'rule_scores': None,
            'hybrid_scores': None,
            'scoring_method': None,
            'use_llm': False,
            'llm_decision': None,
            'selected_plant': None,
            'confidence': None,
            'reasoning': None,
            'alternatives': None,
            'processing_time_ms': None,
            'errors': []
        }
        
        # Run workflow
        logger.info(f"🚀 Starting plant selection for order {order['order_id']}")
        
        config = {"configurable": {"thread_id": order['order_id']}}
        
        try:
            # Execute graph
            final_state = self.graph_app.invoke(initial_state, config)
            
            # Calculate processing time
            processing_time_ms = int((time.time() - start_time) * 1000)
            final_state['processing_time_ms'] = processing_time_ms
            
            # Check for errors
            if final_state.get('errors'):
                logger.error(f"❌ Errors: {final_state['errors']}")
                raise Exception(f"Plant selection failed: {final_state['errors']}")
            
            # Build result
            result = {
                'order_id': order['order_id'],
                'selected_plant': final_state['selected_plant']['plant_code'],
                'origin_port': final_state['selected_plant'].get('origin_port', 'UNKNOWN'),
                'confidence': final_state['confidence'],
                'reasoning': final_state['reasoning'],
                'scoring_method': final_state['scoring_method'],
                'llm_used': final_state.get('llm_decision') is not None,
                'ml_predictions': final_state.get('ml_predictions'),
                'alternatives': [
                    {
                        'plant_code': p['plant_code'],
                        'score': final_state['hybrid_scores'][i] if final_state['hybrid_scores'] else 0
                    }
                    for i, p in enumerate(final_state['alternatives'] or [])
                ],
                'processing_time_ms': processing_time_ms
            }
            
            logger.info(f"✅ Plant selection complete: {result['selected_plant']} in {processing_time_ms}ms")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Agent execution failed: {e}")
            raise
    
    def select_plant_streaming(self, order: Dict[str, Any]):
        """
        Stream workflow execution step-by-step (for monitoring)
        """
        
        initial_state: PlantSelectionState = {
            'order': order,
            'available_plants': [],
            'ml_scores': None,
            'ml_confidences': None,
            'ml_predictions': None,
            'rule_scores': None,
            'hybrid_scores': None,
            'scoring_method': None,
            'use_llm': False,
            'llm_decision': None,
            'selected_plant': None,
            'confidence': None,
            'reasoning': None,
            'alternatives': None,
            'processing_time_ms': None,
            'errors': []
        }
        
        config = {"configurable": {"thread_id": order['order_id']}}
        
        # Stream execution
        for step in self.graph_app.stream(initial_state, config):
            node_name = list(step.keys())[0]
            node_state = step[node_name]
            
            logger.info(f"📍 Executing node: {node_name}")
            
            yield {
                'node': node_name,
                'state': node_state,
                'timestamp': time.time()
            }
