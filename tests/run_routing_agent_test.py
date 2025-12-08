"""
Simple test runner for routing agent
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Now import and run tests
from tests.test_routing_agent import *

if __name__ == "__main__":
    print("=" * 60)
    print("ROUTING AGENT TESTS")
    print("=" * 60)
    
    # Test routing tools
    print("\n1. Testing discover_routes...")
    try:
        result = discover_routes(
            origin_port="USNYC",
            destination_port="CNSHA",
            mode="SEA",
            max_hops=2
        )
        print(f"   ✓ Found {result.get('routes_found', 0)} routes")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Test route scorer
    print("\n2. Testing RouteScorer...")
    try:
        scorer = RouteScorer(priority_mode='cost')
        test_routes = [
            {'total_cost': 1000, 'total_transit_time': 20, 'reliability_score': 0.8, 'hops': 1},
            {'total_cost': 1200, 'total_transit_time': 15, 'reliability_score': 0.9, 'hops': 0}
        ]
        scored = scorer.score_routes(test_routes)
        print(f"   ✓ Scored {len(scored)} routes")
        print(f"   Best route score: {scored[0]['score']}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Test graph builder
    print("\n3. Testing RoutingGraphBuilder...")
    try:
        lanes = [
            {'origin_port': 'A', 'destination_port': 'B', 'carrier': 'C1', 'rate_per_kg': 1.0, 
             'transit_time_days': 10, 'reliability_score': 0.8},
            {'origin_port': 'B', 'destination_port': 'C', 'carrier': 'C2', 'rate_per_kg': 1.5, 
             'transit_time_days': 5, 'reliability_score': 0.9}
        ]
        builder = RoutingGraphBuilder(lanes)
        routes = builder.find_routes('A', 'C', max_hops=2)
        print(f"   ✓ Graph built with {len(builder.graph)} nodes")
        print(f"   ✓ Found {len(routes)} routes from A to C")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    print("\n" + "=" * 60)
    print("TESTS COMPLETE")
    print("=" * 60)
