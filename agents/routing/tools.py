"""
Routing Agent Tools - Route discovery and optimization
"""
from typing import List, Dict, Any, Optional
from langchain.tools import tool
from database.queries import RoutingQueries
import logging

logger = logging.getLogger(__name__)

@tool
def discover_routes(
    origin_port: str,
    destination_port: str,
    mode: str = "SEA",
    max_hops: int = 2,
    max_cost: Optional[float] = None,
    max_transit_time: Optional[int] = None,
    exclude_ports: Optional[List[str]] = None,
    exclude_carriers: Optional[List[str]] = None
) -> Dict[str, Any]:
    """
    Discover all viable routes from origin to destination with up to max_hops transfers.
    
    Args:
        origin_port: Starting port code (e.g., 'USNYC')
        destination_port: Ending port code (e.g., 'CNSHA')
        mode: Transport mode ('SEA', 'AIR', 'RAIL', 'ROAD')
        max_hops: Maximum number of transfers (0=direct, 1=one transfer, 2=two transfers)
        max_cost: Maximum acceptable route cost in USD
        max_transit_time: Maximum acceptable transit time in days
        exclude_ports: List of port codes to avoid
        exclude_carriers: List of carrier codes to avoid
    
    Returns:
        Dictionary with routes list and summary statistics
    """
    try:
        queries = RoutingQueries()
        routes = queries.find_routes(
            origin_port=origin_port,
            destination_port=destination_port,
            mode=mode,
            max_hops=max_hops,
            max_cost=max_cost,
            max_transit_time=max_transit_time,
            exclude_ports=exclude_ports or [],
            exclude_carriers=exclude_carriers or []
        )
        
        return {
            "success": True,
            "routes_found": len(routes),
            "routes": routes,
            "origin": origin_port,
            "destination": destination_port,
            "mode": mode
        }
    except Exception as e:
        logger.error(f"Route discovery failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "routes_found": 0,
            "routes": []
        }


@tool
def get_port_connections(port_code: str, mode: str = "SEA") -> Dict[str, Any]:
    """
    Get all ports directly connected to the given port.
    
    Args:
        port_code: Port code to query (e.g., 'USNYC')
        mode: Transport mode filter
    
    Returns:
        Dictionary with connected ports and available carriers
    """
    try:
        queries = RoutingQueries()
        connections = queries.get_port_connections(port_code, mode)
        
        return {
            "success": True,
            "port": port_code,
            "connections": connections,
            "connection_count": len(connections)
        }
    except Exception as e:
        logger.error(f"Failed to get port connections: {e}")
        return {
            "success": False,
            "error": str(e),
            "connections": []
        }


@tool
def get_lane_rates(
    origin_port: str,
    destination_port: str,
    mode: str = "SEA"
) -> Dict[str, Any]:
    """
    Get freight rates for a specific lane from all available carriers.
    
    Args:
        origin_port: Origin port code
        destination_port: Destination port code
        mode: Transport mode
    
    Returns:
        Dictionary with carrier rates for the lane
    """
    try:
        queries = RoutingQueries()
        rates = queries.get_lane_rates(origin_port, destination_port, mode)
        
        if not rates:
            return {
                "success": False,
                "message": f"No direct service available from {origin_port} to {destination_port}",
                "rates": []
            }
        
        return {
            "success": True,
            "origin": origin_port,
            "destination": destination_port,
            "mode": mode,
            "rates": rates,
            "cheapest_rate": min(r['rate_per_kg'] for r in rates),
            "fastest_transit": min(r['transit_time_days'] for r in rates)
        }
    except Exception as e:
        logger.error(f"Failed to get lane rates: {e}")
        return {
            "success": False,
            "error": str(e),
            "rates": []
        }


@tool
def validate_route_feasibility(
    route_segments: List[Dict[str, Any]],
    weight_kg: float,
    required_delivery_date: Optional[str] = None
) -> Dict[str, Any]:
    """
    Validate if a multi-hop route is feasible given cargo specifications.
    
    Args:
        route_segments: List of segment dicts with carrier, origin, destination
        weight_kg: Cargo weight in kilograms
        required_delivery_date: ISO date string for required delivery
    
    Returns:
        Dictionary with feasibility status and warnings
    """
    try:
        queries = RoutingQueries()
        result = queries.validate_route(route_segments, weight_kg, required_delivery_date)
        
        return {
            "success": True,
            "feasible": result["is_feasible"],
            "total_cost": result["total_cost"],
            "total_transit_time": result["total_transit_time"],
            "warnings": result.get("warnings", []),
            "issues": result.get("issues", [])
        }
    except Exception as e:
        logger.error(f"Route validation failed: {e}")
        return {
            "success": False,
            "feasible": False,
            "error": str(e)
        }
