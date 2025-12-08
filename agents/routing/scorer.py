"""
Route Scoring Module - Multi-criteria route evaluation
"""
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class RouteScorer:
    """
    Multi-criteria route scoring system supporting different optimization priorities.
    """
    
    # Scoring weights for different priority modes
    PRIORITY_WEIGHTS = {
        'speed': {'cost': 0.25, 'time': 0.50, 'reliability': 0.25},
        'cost': {'cost': 0.60, 'time': 0.20, 'reliability': 0.20},
        'balanced': {'cost': 0.35, 'time': 0.35, 'reliability': 0.30},
        'reliable': {'cost': 0.25, 'time': 0.25, 'reliability': 0.50}
    }
    
    def __init__(self, priority_mode: str = 'balanced'):
        """
        Initialize route scorer with priority mode.
        
        Args:
            priority_mode: One of 'speed', 'cost', 'balanced', 'reliable'
        """
        self.priority_mode = priority_mode
        if priority_mode not in self.PRIORITY_WEIGHTS:
            logger.warning(f"Unknown priority mode '{priority_mode}', using 'balanced'")
            self.priority_mode = 'balanced'
        
        self.weights = self.PRIORITY_WEIGHTS[self.priority_mode]
    
    def score_routes(self, routes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Score and rank a list of routes using multi-criteria analysis.
        
        Args:
            routes: List of route dictionaries with cost, time, reliability metrics
        
        Returns:
            Routes with added 'score' field, sorted by score descending
        """
        if not routes:
            return []
        
        # Normalize metrics across all routes
        normalized = self._normalize_metrics(routes)
        
        # Calculate composite scores
        for i, route in enumerate(routes):
            norm = normalized[i]
            
            # Higher score is better (inverted for cost and time)
            score = (
                self.weights['cost'] * norm['cost_score'] +
                self.weights['time'] * norm['time_score'] +
                self.weights['reliability'] * norm['reliability_score']
            )
            
            route['score'] = round(score * 10, 2)  # Scale to 0-10
            route['score_breakdown'] = {
                'cost_score': round(norm['cost_score'] * 10, 2),
                'time_score': round(norm['time_score'] * 10, 2),
                'reliability_score': round(norm['reliability_score'] * 10, 2)
            }
        
        # Sort by score descending
        routes.sort(key=lambda r: r['score'], reverse=True)
        
        return routes
    
    def _normalize_metrics(self, routes: List[Dict[str, Any]]) -> List[Dict[str, float]]:
        """
        Normalize route metrics to 0-1 scale for fair comparison.
        
        Args:
            routes: List of route dictionaries
        
        Returns:
            List of normalized score dictionaries
        """
        # Extract metrics
        costs = [r['total_cost'] for r in routes]
        times = [r['total_transit_time'] for r in routes]
        reliabilities = [r.get('reliability_score', 0.75) for r in routes]
        
        # Find min/max for normalization
        min_cost, max_cost = min(costs), max(costs)
        min_time, max_time = min(times), max(times)
        min_rel, max_rel = min(reliabilities), max(reliabilities)
        
        normalized = []
        for route in routes:
            # Normalize (invert cost and time so lower is better = higher score)
            norm_cost = self._normalize_inverse(
                route['total_cost'], min_cost, max_cost
            )
            norm_time = self._normalize_inverse(
                route['total_transit_time'], min_time, max_time
            )
            norm_reliability = self._normalize_direct(
                route.get('reliability_score', 0.75), min_rel, max_rel
            )
            
            normalized.append({
                'cost_score': norm_cost,
                'time_score': norm_time,
                'reliability_score': norm_reliability
            })
        
        return normalized
    
    @staticmethod
    def _normalize_inverse(value: float, min_val: float, max_val: float) -> float:
        """Normalize metric where lower is better (cost, time)."""
        if max_val == min_val:
            return 1.0
        return 1.0 - ((value - min_val) / (max_val - min_val))
    
    @staticmethod
    def _normalize_direct(value: float, min_val: float, max_val: float) -> float:
        """Normalize metric where higher is better (reliability)."""
        if max_val == min_val:
            return 1.0
        return (value - min_val) / (max_val - min_val)
    
    def get_best_route(self, routes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Get the highest scoring route.
        
        Args:
            routes: List of route dictionaries
        
        Returns:
            Best route dictionary or None if no routes
        """
        if not routes:
            return None
        
        scored_routes = self.score_routes(routes)
        return scored_routes[0]
    
    def compare_routes(self, route_a: Dict[str, Any], route_b: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compare two routes and return detailed comparison.
        
        Args:
            route_a: First route dictionary
            route_b: Second route dictionary
        
        Returns:
            Comparison results with recommendation
        """
        scored = self.score_routes([route_a, route_b])
        winner = scored[0]
        
        return {
            'winner': 'route_a' if winner == route_a else 'route_b',
            'score_difference': abs(scored[0]['score'] - scored[1]['score']),
            'route_a_score': scored[0]['score'] if scored[0] == route_a else scored[1]['score'],
            'route_b_score': scored[0]['score'] if scored[0] == route_b else scored[1]['score'],
            'reasoning': self._generate_comparison_reasoning(scored[0], scored[1])
        }
    
    def _generate_comparison_reasoning(self, winner: Dict, loser: Dict) -> str:
        """Generate human-readable comparison reasoning."""
        reasons = []
        
        if winner['total_cost'] < loser['total_cost']:
            savings = loser['total_cost'] - winner['total_cost']
            reasons.append(f"${savings:.2f} cheaper")
        
        if winner['total_transit_time'] < loser['total_transit_time']:
            time_saved = loser['total_transit_time'] - winner['total_transit_time']
            reasons.append(f"{time_saved} days faster")
        
        if winner.get('reliability_score', 0) > loser.get('reliability_score', 0):
            reasons.append("higher reliability")
        
        if winner['hops'] < loser['hops']:
            reasons.append("fewer transfers")
        
        return "Winner selected due to: " + ", ".join(reasons) if reasons else "Marginal advantage in composite score"
