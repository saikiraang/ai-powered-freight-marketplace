"""
Test Consolidation Agent
"""
import sys
import os

# Add project root to Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.consolidation.agent import ConsolidationAgent
from utils.logger import setup_logger

logger = setup_logger("test_consolidation", "INFO")

print("=" * 70)
print("🔄 TESTING CONSOLIDATION AGENT (OpenAI)")
print("=" * 70)

try:
    agent = ConsolidationAgent(enable_checkpointing=False)
    print("✅ Agent initialized successfully")
except Exception as e:
    print(f"❌ Agent initialization failed: {e}")
    sys.exit(1)

# Test 1: Find all opportunities
print("\n📊 Test 1: Scanning for all consolidation opportunities...")
try:
    opportunities = agent.scan_all_opportunities()
    print(f"✅ Found {len(opportunities)} consolidation opportunities")
    
    for i, opp in enumerate(opportunities[:3], 1):
        print(f"\n{i}. {opp['recommendation']}")
        print(f"   Customer: {opp.get('customer', 'N/A')}")
        print(f"   Orders: {opp['total_candidate_count']}")
        print(f"   Savings: ${opp['savings']:.2f} ({opp['savings_percentage']:.1f}%)")
        print(f"   Confidence: {opp['confidence']:.2f}")
        
except Exception as e:
    print(f"❌ Test 1 failed: {e}")
    import traceback
    traceback.print_exc()

# Test 2: Specific customer/destination
print("\n📦 Test 2: Testing specific consolidation opportunity...")
try:
    result = agent.find_and_execute_opportunities(
        time_window_hours=48,
        customer=None,  # Will find first available
        destination_port="PORT09",
        service_level="DTD"
    )
    
    print(f"\n✅ Result: {result['recommendation']}")
    print(f"   Candidate orders: {result['total_candidate_count']}")
    print(f"   Savings: ${result['savings']:.2f} ({result['savings_percentage']:.1f}%)")
    print(f"   Reasoning: {result['reasoning'][:200]}...")
    
    if result.get('consolidation_group_id'):
        print(f"   Group ID: {result['consolidation_group_id']}")
        print(f"   Orders consolidated: {len(result['selected_orders'])}")
    
except Exception as e:
    print(f"❌ Test 2 failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
print("✅ CONSOLIDATION AGENT TESTING COMPLETE")
print("=" * 70)
