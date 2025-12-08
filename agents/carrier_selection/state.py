from typing import TypedDict, Dict, Any, List, Optional, Annotated
import operator

class CarrierSelectionState(TypedDict):
    order: Dict[str, Any]

    candidate_rates: List[Dict[str, Any]]

    ml_scores: Optional[List[float]]
    ml_predictions: Optional[Dict[str, List[float]]]
    rule_scores: Optional[List[float]]
    hybrid_scores: Optional[List[float]]
    scoring_method: Optional[str]

    use_llm: bool
    llm_decision: Optional[Dict[str, Any]]

    selected_rate: Optional[Dict[str, Any]]
    selected_carrier: Optional[str]
    confidence: Optional[float]
    reasoning: Optional[str]
    alternatives: Optional[List[Dict[str, Any]]]

    processing_time_ms: Optional[int]
    errors: Annotated[List[str], operator.add]
