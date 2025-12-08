"""
Routing Agent - Main orchestrator for route optimization
"""
from typing import Dict, Any, List, Optional
from typing_extensions import TypedDict
import logging


# Import individual tool functions
from .tools import (
    discover_routes, 
    get_port_connections, 
    get_lane_rates, 
    validate_route_feasibility
)
from .scorer import RouteScorer
from database.queries import RoutingQueries


logger = logging.getLogger(__name__)


class RoutingState(TypedDict):
    """State for routing agent workflow"""
    origin_port: str
    destination_port: str
    mode: str
    weight_kg: float
    priority_mode: str
    max_cost: Optional[float]
    max_transit_time: Optional[int]
    exclude_ports: Optional[List[str]]
    exclude_carriers: Optional[List[str]]
    discovered_routes: List[Dict[str, Any]]
    selected_route: Optional[Dict[str, Any]]
    alternatives: List[Dict[str, Any]]
    messages: List[str]
    errors: List[str]


class RoutingAgent:
    """
    Routing Agent for finding optimal multi-hop freight routes
    """
    
    def __init__(self):
        """Initialize routing agent."""
        self.queries = RoutingQueries()
        logger.info("Routing Agent initialized")
    
    def find_optimal_route(
        self,
        origin_port: str,
        destination_port: str,
        mode: str = "SEA",
        weight_kg: float = 1000,
        priority_mode: str = "balanced",
        max_cost: Optional[float] = None,
        max_transit_time: Optional[int] = None,
        exclude_ports: Optional[List[str]] = None,
        exclude_carriers: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Find optimal route from origin to destination.
        
        Args:
            origin_port: Origin port code (e.g., 'USNYC')
            destination_port: Destination port code (e.g., 'CNSHA')
            mode: Transport mode (SEA, AIR, ROAD, RAIL)
            weight_kg: Shipment weight in kilograms
            priority_mode: Optimization priority (speed, cost, balanced, reliable)
            max_cost: Maximum acceptable cost in USD
            max_transit_time: Maximum acceptable transit time in days
            exclude_ports: List of port codes to avoid
            exclude_carriers: List of carrier codes to avoid
        
        Returns:
            Dictionary with selected route and alternatives
        """
        try:
            logger.info(f"Finding route: {origin_port} → {destination_port} ({mode}, {weight_kg}kg)")
            
            # Step 1: Discover all viable routes
            routes = self.queries.find_routes(
                origin_port=origin_port,
                destination_port=destination_port,
                mode=mode,
                max_hops=2,
                max_cost=max_cost,
                max_transit_time=max_transit_time,
                exclude_ports=exclude_ports or [],
                exclude_carriers=exclude_carriers or []
            )
            
            if not routes:
                logger.warning(f"No routes found from {origin_port} to {destination_port}")
                return {
                    "success": False,
                    "error": f"No viable routes found from {origin_port} to {destination_port}",
                    "route": None,
                    "alternatives": [],
                    "total_routes_evaluated": 0
                }
            
            # Step 2: Adjust costs based on actual weight (convert Decimal to float)
            for route in routes:
                # Recalculate costs with actual weight (routes use 1000kg standard)
                weight_factor = float(weight_kg) / 1000.0
                route['total_cost'] = round(float(route['total_cost']) * weight_factor, 2)
                for segment in route['segments']:
                    segment['segment_cost'] = round(float(segment['segment_cost']) * weight_factor, 2)
            
            # Step 3: Score and rank routes
            scorer = RouteScorer(priority_mode=priority_mode)
            scored_routes = scorer.score_routes(routes)
            
            # Step 4: Select best route
            best_route = scored_routes[0]
            alternatives = scored_routes[1:3] if len(scored_routes) > 1 else []
            
            logger.info(
                f"✅ Selected route: {best_route['hops']} hops, "
                f"${best_route['total_cost']:.2f}, "
                f"{best_route['total_transit_time']} days, "
                f"score: {best_route['score']}/10"
            )
            
            return {
                "success": True,
                "route": best_route,
                "alternatives": alternatives,
                "total_routes_evaluated": len(routes),
                "priority_mode": priority_mode,
                "origin_port": origin_port,
                "destination_port": destination_port,
                "weight_kg": weight_kg
            }
            
        except Exception as e:
            logger.error(f"❌ Routing failed: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "route": None,
                "alternatives": [],
                "total_routes_evaluated": 0
            }
    
    def validate_route(
        self,
        route_segments: List[Dict[str, Any]],
        weight_kg: float,
        required_delivery_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Validate a route's feasibility.
        
        Args:
            route_segments: List of route segments
            weight_kg: Cargo weight
            required_delivery_date: Required delivery date
        
        Returns:
            Validation result dictionary
        """
        return self.queries.validate_route(
            route_segments=route_segments,
            weight_kg=weight_kg,
            required_delivery_date=required_delivery_date
        )
    
    def save_route(self, route_data: Dict[str, Any]) -> int:
        """
        Save a route to the database.
        
        Args:
            route_data: Route dictionary with path, segments, costs
        
        Returns:
            route_id of saved route
        """
        return self.queries.save_route(route_data)
    
    def get_port_connections(self, port_code: str, mode: str = "SEA") -> List[Dict[str, Any]]:
        """
        Get all ports directly connected to given port.
        
        Args:
            port_code: Port code to query
            mode: Transport mode filter
        
        Returns:
            List of connected ports with rates
        """
        return self.queries.get_port_connections(port_code, mode)
    
    def get_lane_rates(
        self,
        origin_port: str,
        destination_port: str,
        mode: str = "SEA"
    ) -> List[Dict[str, Any]]:
        """
        Get all carrier rates for a specific lane.
        
        Args:
            origin_port: Origin port code
            destination_port: Destination port code
            mode: Transport mode
        
        Returns:
            List of carrier rates
        """
        return self.queries.get_lane_rates(origin_port, destination_port, mode)
