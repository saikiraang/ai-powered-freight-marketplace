"""
Graph Builder - Constructs routing graph from freight network data
"""
from typing import List, Dict, Any, Set, Tuple
import logging
from collections import defaultdict, deque

logger = logging.getLogger(__name__)

class RoutingGraphBuilder:
    """
    Builds a directed graph representation of the freight network
    and performs multi-hop route discovery using BFS/DFS.
    """
    
    def __init__(self, lanes: List[Dict[str, Any]]):
        """
        Initialize graph from freight rate lanes.
        
        Args:
            lanes: List of freight lane dicts with origin_port, destination_port, carrier info
        """
        self.graph = defaultdict(list)  # adjacency list
        self.lanes_map = {}  # (origin, dest) -> list of lane options
        self._build_graph(lanes)
    
    def _build_graph(self, lanes: List[Dict[str, Any]]):
        """Build adjacency list representation of freight network."""
        for lane in lanes:
            origin = lane['origin_port']
            destination = lane['destination_port']
            
            # Add edge to graph
            if destination not in self.graph[origin]:
                self.graph[origin].append(destination)
            
            # Store lane details
            key = (origin, destination)
            if key not in self.lanes_map:
                self.lanes_map[key] = []
            self.lanes_map[key].append(lane)
    
    def find_routes(
        self,
        origin: str,
        destination: str,
        max_hops: int = 2,
        exclude_ports: Set[str] = None,
        exclude_carriers: Set[str] = None
    ) -> List[List[str]]:
        """
        Find all possible routes from origin to destination within max_hops.
        
        Args:
            origin: Origin port code
            destination: Destination port code
            max_hops: Maximum number of intermediate stops
            exclude_ports: Set of ports to avoid
            exclude_carriers: Set of carriers to avoid
        
        Returns:
            List of routes, where each route is a list of port codes
        """
        exclude_ports = exclude_ports or set()
        exclude_carriers = exclude_carriers or set()
        
        # Check if excluded ports block the route
        if origin in exclude_ports or destination in exclude_ports:
            return []
        
        all_routes = []
        
        # BFS with path tracking
        queue = deque([(origin, [origin], 0)])  # (current_port, path, hops)
        
        while queue:
            current, path, hops = queue.popleft()
            
            # Reached destination
            if current == destination:
                all_routes.append(path)
                continue
            
            # Max hops exceeded
            if hops >= max_hops + 1:
                continue
            
            # Explore neighbors
            for next_port in self.graph.get(current, []):
                # Skip excluded ports
                if next_port in exclude_ports:
                    continue
                
                # Skip if already visited (avoid cycles)
                if next_port in path:
                    continue
                
                # Check if lane uses excluded carriers
                lane_key = (current, next_port)
                lanes = self.lanes_map.get(lane_key, [])
                available_lanes = [
                    l for l in lanes 
                    if l['carrier'] not in exclude_carriers
                ]
                
                if not available_lanes:
                    continue  # No valid carriers for this segment
                
                # Add to queue
                queue.append((next_port, path + [next_port], hops + 1))
        
        return all_routes
    
    def build_route_details(
        self,
        route_path: List[str],
        weight_kg: float = 1000,
        exclude_carriers: Set[str] = None
    ) -> Dict[str, Any]:
        """
        Build detailed route information including costs and carriers.
        
        Args:
            route_path: List of port codes representing the route
            weight_kg: Shipment weight for cost calculation
            exclude_carriers: Set of carriers to avoid
        
        Returns:
            Detailed route dictionary with segments, costs, timing
        """
        exclude_carriers = exclude_carriers or set()
        
        segments = []
        total_cost = 0
        total_transit_time = 0
        
        # Build each segment
        for i in range(len(route_path) - 1):
            origin = route_path[i]
            dest = route_path[i + 1]
            
            # Get available lanes
            lane_key = (origin, dest)
            lanes = self.lanes_map.get(lane_key, [])
            available = [l for l in lanes if l['carrier'] not in exclude_carriers]
            
            if not available:
                logger.warning(f"No valid lanes for segment {origin} -> {dest}")
                return None
            
            # Select cheapest carrier for this segment
            best_lane = min(available, key=lambda x: x['rate_per_kg'])
            
            segment_cost = best_lane['rate_per_kg'] * weight_kg
            
            segments.append({
                'segment_number': i + 1,
                'origin_port': origin,
                'destination_port': dest,
                'carrier': best_lane['carrier'],
                'rate_per_kg': best_lane['rate_per_kg'],
                'segment_cost': round(segment_cost, 2),
                'transit_time_days': best_lane['transit_time_days'],
                'reliability_score': best_lane.get('reliability_score', 0.75)
            })
            
            total_cost += segment_cost
            total_transit_time += best_lane['transit_time_days']
        
        # Calculate average reliability
        avg_reliability = sum(s['reliability_score'] for s in segments) / len(segments)
        
        return {
            'route_path': route_path,
            'hops': len(route_path) - 1,
            'segments': segments,
            'total_cost': round(total_cost, 2),
            'total_transit_time': total_transit_time,
            'reliability_score': round(avg_reliability, 3),
            'carriers': [s['carrier'] for s in segments]
        }
    
    def get_all_route_details(
        self,
        routes: List[List[str]],
        weight_kg: float = 1000,
        exclude_carriers: Set[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Build detailed information for all routes.
        
        Args:
            routes: List of route paths
            weight_kg: Shipment weight
            exclude_carriers: Carriers to exclude
        
        Returns:
            List of detailed route dictionaries
        """
        detailed_routes = []
        
        for route_path in routes:
            details = self.build_route_details(route_path, weight_kg, exclude_carriers)
            if details:
                detailed_routes.append(details)
        
        return detailed_routes
