
"""
Scoring algorithms for consolidation decisions
"""


class ConsolidationScorer:
    """Scoring algorithms for consolidation decisions"""
    
    @staticmethod
    def calculate_consolidation_score(
        savings_pct: float,
        risk_count: int,
        order_count: int,
        time_spread_hours: float
    ) -> float:
        """
        Calculate consolidation attractiveness score (0-1)
        
        Higher score = better consolidation opportunity
        
        Args:
            savings_pct: Percentage savings from consolidation
            risk_count: Number of risk factors identified
            order_count: Number of orders to consolidate
            time_spread_hours: Time spread between orders
            
        Returns:
            Score between 0-1 (higher is better)
        """
        # Savings component (0-0.5)
        savings_score = min(savings_pct / 30.0, 0.5)  # 30% savings = max
        
        # Risk component (0-0.25)
        risk_score = max(0, 0.25 - (risk_count * 0.05))
        
        # Volume component (0-0.15)
        volume_score = min(order_count / 10.0, 1.0) * 0.15
        
        # Time component (0-0.10)
        time_score = max(0, 0.10 - (time_spread_hours / 240.0))
        
        total_score = savings_score + risk_score + volume_score + time_score
        
        return round(total_score, 3)
    
    @staticmethod
    def calculate_risk_penalty(
        urgent_orders: int,
        fragile_orders: int,
        temperature_controlled: int,
        total_orders: int
    ) -> float:
        """
        Calculate risk penalty for consolidation
        
        Returns:
            Penalty score (0-1, lower is better)
        """
        if total_orders == 0:
            return 0.0
        
        urgent_penalty = (urgent_orders / total_orders) * 0.4
        fragile_penalty = (fragile_orders / total_orders) * 0.3
        temp_penalty = (temperature_controlled / total_orders) * 0.3
        
        return min(urgent_penalty + fragile_penalty + temp_penalty, 1.0)
