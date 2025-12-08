"""
Rule-based scoring tools for plant selection
"""
import numpy as np
from typing import Dict, Any, Tuple
import logging

from config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class PlantScoringTools:
    """Rule-based scoring algorithms"""
    
    @staticmethod
    def calculate_rule_score(plant: Dict[str, Any], order: Dict[str, Any]) -> Tuple[float, Dict[str, float]]:
        """
        Calculate rule-based score using weighted criteria
        
        Returns:
            total_score: Weighted score (0-1)
            breakdown: Component scores
        """
        from decimal import Decimal  # ✅ ADD THIS
        
        # Helper to convert Decimal to float
        def to_float(value, default=0.0):
            if value is None:
                return default
            if isinstance(value, Decimal):
                return float(value)
            return float(value)
        
        # Component 1: Capacity Score (inverse of utilization)
        utilization = to_float(plant.get('overall_utilization', 0.5))
        capacity_score = 1.0 - utilization
        
        # Penalty if very close to capacity
        if plant.get('available_slots', 100) < 10:
            capacity_score *= 0.7
        
        # Component 2: Reliability Score (on-time rate)
        reliability_score = to_float(plant.get('on_time_rate', 0.90))
        
        # Component 3: Cost Score (inverse of cost, normalized)
        avg_cost = to_float(plant.get('avg_cost', 1000))
        max_cost = 5000.0  # ✅ Ensure float
        cost_score = 1.0 - min(avg_cost / max_cost, 1.0)
        
        # Component 4: Distance/TPT Score (inverse of transit time)
        avg_tpt = to_float(plant.get('avg_tpt', 2.0))
        max_tpt = 10.0
        distance_score = 1.0 - min(avg_tpt / max_tpt, 1.0)
        
        # Component 5: Affinity Score (default 0.5 if no history)
        affinity_score = 0.5  # Placeholder
        
        # Weighted sum
        total_score = (
            capacity_score * settings.WEIGHT_CAPACITY +
            reliability_score * settings.WEIGHT_RELIABILITY +
            cost_score * settings.WEIGHT_COST +
            affinity_score * settings.WEIGHT_AFFINITY +
            distance_score * settings.WEIGHT_DISTANCE
        )
        
        breakdown = {
            'capacity_score': capacity_score,
            'reliability_score': reliability_score,
            'cost_score': cost_score,
            'affinity_score': affinity_score,
            'distance_score': distance_score
        }
        
        return total_score, breakdown
