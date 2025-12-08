"""
Test Suite for Routing Agent - Using Real Database Data
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.routing.tools import discover_routes, get_port_connections, get_lane_rates
from agents.routing.scorer import RouteScorer
from agents.routing.graph_builder import RoutingGraphBuilder
from agents.routing.agent import RoutingAgent
from database.queries import RoutingQueries

print("="*70)
print("ROUTING AGENT TEST SUITE - Using Real Data")
print("="*70)

# Test 1: Route Scorer
print("\n[TEST 1] RouteScorer - Multi-criteria route ranking")
print("-" * 70)
try:
    scorer = RouteScorer(priority_mode='cost')
    test_routes = [
        {
            'route_path': ['PORT08', 'PORT09'],
            'total_cost': 1500,
            'total_transit_time': 2,
            'reliability_score': 0.85,
            'hops': 0
        },
        {
            'route_path': ['PORT08', 'PORT04', 'PORT09'],
            'total_cost': 1200,
            'total_transit_time': 4,
            'reliability_score': 0.75,
            'hops': 1
        }
    ]
    scored_routes = scorer.score_routes(test_routes)
    print(f"✓ Scored {len(scored_routes)} routes")
    print(f"  Best route: {' → '.join(scored_routes[0]['route_path'])}")
    print(f"  Score: {scored_routes[0]['score']}/10")
    print(f"  Cost: ${scored_routes[0]['total_cost']}")
    print("✅ PASSED")
except Exception as e:
    print(f"❌ FAILED: {e}")

# Test 2: Graph Builder
print("\n[TEST 2] RoutingGraphBuilder - Graph construction and pathfinding")
print("-" * 70)
try:
    # Using actual port codes from your database
    lanes = [
        {
            'origin_port': 'PORT08',
            'destination_port': 'PORT09',
            'carrier': 'V444_6',
            'rate_per_kg': 0.7132,
            'transit_time_days': 2,
            'reliability_score': 0.8
        },
        {
            'origin_port': 'PORT09',
            'destination_port': 'PORT04',
            'carrier': 'V444_9',
            'rate_per_kg': 1.2,
            'transit_time_days': 3,
            'reliability_score': 0.9
        },
        {
            'origin_port': 'PORT08',
            'destination_port': 'PORT04',
            'carrier': 'V444_0',
            'rate_per_kg': 1.8,
            'transit_time_days': 2,
            'reliability_score': 0.85
        }
    ]
    
    builder = RoutingGraphBuilder(lanes)
    routes = builder.find_routes('PORT08', 'PORT04', max_hops=2)
    
    print(f"✓ Graph built with {len(builder.graph)} nodes")
    print(f"✓ Found {len(routes)} routes from PORT08 to PORT04")
    for i, route in enumerate(routes, 1):
        print(f"  Route {i}: {' → '.join(route)}")
    
    # Build detailed route
    if routes:
        detailed = builder.build_route_details(routes[0], weight_kg=1000)
        if detailed:
            print(f"✓ Route details: {detailed['hops']} hops, ${detailed['total_cost']:.2f}")
    print("✅ PASSED")
except Exception as e:
    print(f"❌ FAILED: {e}")

# Test 3: Database Queries
print("\n[TEST 3] RoutingQueries - Database connectivity")
print("-" * 70)
try:
    queries = RoutingQueries()
    
    print("✓ Database connection established")
    
    # Test with actual port from your data
    connections = queries.get_port_connections('PORT08', 'AIR')
    print(f"✓ Port connections query: {len(connections)} connections found")
    if connections:
        print(f"  Sample: PORT08 → {connections[0].get('destination_port', 'N/A')}")
    
    # Test lane rates with actual ports
    rates = queries.get_lane_rates('PORT08', 'PORT09', 'AIR')
    print(f"✓ Lane rates query: {len(rates)} carriers found")
    if rates:
        print(f"  Cheapest carrier: {rates[0].get('carrier', 'N/A')} @ ${rates[0].get('rate_per_kg', 0):.4f}/kg")
    
    print("✅ PASSED")
except Exception as e:
    print(f"❌ FAILED: {e}")
    import traceback
    traceback.print_exc()

# Test 4: Routing Agent
print("\n[TEST 4] RoutingAgent - End-to-end route finding")
print("-" * 70)
try:
    agent = RoutingAgent()
    print("✓ Routing agent initialized")
    
    # Try to find a route with actual ports from your data
    result = agent.find_optimal_route(
        origin_port='PORT08',
        destination_port='PORT09',
        mode='AIR',
        weight_kg=250,  # Within weight range from your data
        priority_mode='balanced'
    )
    
    if result['success']:
        print(f"✓ Route found!")
        print(f"  Origin: {result['origin_port']}")
        print(f"  Destination: {result['destination_port']}")
        print(f"  Routes evaluated: {result['total_routes_evaluated']}")
        if result['route']:
            print(f"  Best route: {' → '.join(result['route']['route_path'])}")
            print(f"  Cost: ${result['route']['total_cost']:.2f}")
            print(f"  Transit time: {result['route']['total_transit_time']} days")
            print(f"  Score: {result['route']['score']}/10")
            print(f"  Carriers: {', '.join(result['route']['carriers'])}")
        print("✅ PASSED")
    else:
        print(f"⚠️  No routes found")
        print(f"  Error: {result.get('error')}")
        print("⚠️  PARTIAL PASS (agent works, checking data...)")
        
        # Debug: Check if direct lane exists
        queries = RoutingQueries()
        direct_rates = queries.get_lane_rates('PORT08', 'PORT09', 'AIR')
        if direct_rates:
            print(f"  → Direct lane exists with {len(direct_rates)} carriers")
        else:
            print(f"  → No direct AIR lane from PORT08 to PORT09")
            
except Exception as e:
    print(f"❌ FAILED: {e}")
    import traceback
    traceback.print_exc()

# Test 5: Tool Functions
print("\n[TEST 5] Tool Functions - LangChain tool decorators")
print("-" * 70)
try:
    # Test discover_routes tool with actual data
    result = discover_routes.invoke({
        "origin_port": 'PORT08',
        "destination_port": 'PORT09',
        "mode": 'AIR',
        "max_hops": 2
    })
    print(f"✓ discover_routes tool executed")
    print(f"  Success: {result['success']}")
    print(f"  Routes found: {result['routes_found']}")
    
    # Test get_port_connections tool
    result = get_port_connections.invoke({
        "port_code": 'PORT08',
        "mode": 'AIR'
    })
    print(f"✓ get_port_connections tool executed")
    print(f"  Success: {result['success']}")
    print(f"  Connections: {result.get('connection_count', 0)}")
    
    # Test get_lane_rates tool
    result = get_lane_rates.invoke({
        "origin_port": 'PORT08',
        "destination_port": 'PORT09',
        "mode": 'AIR'
    })
    print(f"✓ get_lane_rates tool executed")
    print(f"  Success: {result['success']}")
    if result['success']:
        print(f"  Carriers available: {len(result.get('rates', []))}")
        if result.get('rates'):
            print(f"  Cheapest rate: ${result['cheapest_rate']:.4f}/kg")
    
    print("✅ PASSED")
except Exception as e:
    print(f"❌ FAILED: {e}")
    import traceback
    traceback.print_exc()

# Summary
print("\n" + "="*70)
print("TEST SUITE COMPLETE")
print("="*70)
print("\n💡 Test Configuration:")
print("   Origin: PORT08 (from freight_rates)")
print("   Destination: PORT09 (Los Angeles Port)")
print("   Mode: AIR")
print("   Carriers: V444_6, V444_0, V444_9, etc.")
print("   Weight Range: 250-500 kg\n")
