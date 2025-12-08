"""
LangGraph state schema for plant selection
"""
from typing import TypedDict, List, Dict, Any, Optional
import operator

class PlantSelectionState(TypedDict):
    """State for plant selection workflow"""
    
    # Input
    order: Dict[str, Any]
    
    # Data gathering
    available_plants: List[Dict[str, Any]]
    
    # ML predictions
    ml_scores: Optional[List[float]]
    ml_confidences: Optional[List[float]]
    ml_predictions: Optional[Dict[str, Any]]
    
    # Rule-based scoring
    rule_scores: Optional[List[float]]
    
    # Hybrid scores
    hybrid_scores: Optional[List[float]]
    scoring_method: Optional[str]
    
    # LLM reasoning
    use_llm: bool
    llm_decision: Optional[Dict[str, Any]]
    
    # Final decision
    selected_plant: Optional[Dict[str, Any]]
    confidence: Optional[float]
    reasoning: Optional[str]
    alternatives: Optional[List[Dict[str, Any]]]
    
    # Metadata
    processing_time_ms: Optional[int]
    errors: List[str]
