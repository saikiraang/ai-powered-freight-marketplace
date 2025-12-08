"""
Test Plant Coordinator Agent with ML + LLM
"""
import logging
from agents.plant_coordinator.agent import PlantCoordinatorHybridAgent
from utils.logger import setup_logger

# Setup logging
logger = setup_logger("test_agent", "INFO")

print("="*70)
print("🤖 TESTING PLANT COORDINATOR AGENT WITH ML + LLM")
print("="*70)

# Initialize agent
try:
    agent = PlantCoordinatorHybridAgent(enable_checkpointing=False)
except Exception as e:
    print(f"❌ Failed to initialize agent: {e}")
    print("\nPlease ensure:")
    print("  1. All model files exist in ./models/")
    print("  2. Database is running and accessible")
    print("  3. .env file has OPENAI_API_KEY set")
    exit(1)

# Test Order 1: Standard Truck Shipment
print("\n" + "="*70)
print("📦 TEST ORDER 1: Standard Truck Shipment")
print("="*70)

test_order_1 = {
    'order_id': 99990001,  # ✅ CHANGED: Use numeric ID
    'customer': 'V555555_6',
    'destination_port': 'PORT09',
    'mode': 'TRUCK',
    'service_level': 'CRF',
    'weight': 450.0,
    'unit_quantity': 100,
    'product_id': 1000
}

print(f"Order ID: {test_order_1['order_id']}")
print(f"Customer: {test_order_1['customer']}")
print(f"Destination: {test_order_1['destination_port']}")
print(f"Mode: {test_order_1['mode']}")
print(f"Weight: {test_order_1['weight']} kg")
print(f"Service Level: {test_order_1['service_level']}")

try:
    result_1 = agent.select_plant(test_order_1)
    
    print(f"\n🎯 RESULT:")
    print(f"  Selected Plant: {result_1['selected_plant']}")
    print(f"  Origin Port: {result_1['origin_port']}")
    print(f"  Confidence: {result_1['confidence']:.3f}")
    print(f"  Scoring Method: {result_1['scoring_method']}")
    print(f"  LLM Used: {result_1['llm_used']}")
    print(f"  Processing Time: {result_1['processing_time_ms']}ms")
    
    print(f"\n  📝 Reasoning:")
    print(f"  {result_1['reasoning']}")
    
    if result_1.get('ml_predictions'):
        print(f"\n  📊 ML Predictions:")
        ml_pred = result_1['ml_predictions']
        print(f"    Predicted Cost: ${ml_pred['predicted_costs'][0]:.2f}")
        print(f"    Predicted TPT: {ml_pred['predicted_tpts'][0]:.1f} days")
        print(f"    Delay Risk: {ml_pred['delay_risks'][0]:.2%}")
    
    print(f"\n  🔄 Top Alternatives:")
    for alt in result_1['alternatives'][:3]:
        print(f"    - {alt['plant_code']}: score={alt['score']:.3f}")
    
    print("\n✅ TEST 1 PASSED")

except Exception as e:
    print(f"\n❌ TEST 1 FAILED: {e}")
    import traceback
    traceback.print_exc()


# Test Order 2: Air Shipment (Different mode)
print("\n\n" + "="*70)
print("📦 TEST ORDER 2: Urgent Air Shipment")
print("="*70)

test_order_2 = {
    'order_id': 99990002,  # ✅ CHANGED: Use numeric ID
    'customer': 'V555555_9',
    'destination_port': 'PORT04',
    'mode': 'AIR',
    'service_level': 'DTD',
    'weight': 150.0,
    'unit_quantity': 50,
    'product_id': 2000
}

print(f"Order ID: {test_order_2['order_id']}")
print(f"Customer: {test_order_2['customer']}")
print(f"Destination: {test_order_2['destination_port']}")
print(f"Mode: {test_order_2['mode']}")
print(f"Weight: {test_order_2['weight']} kg")
print(f"Service Level: {test_order_2['service_level']}")

try:
    result_2 = agent.select_plant(test_order_2)
    
    print(f"\n🎯 RESULT:")
    print(f"  Selected Plant: {result_2['selected_plant']}")
    print(f"  Confidence: {result_2['confidence']:.3f}")
    print(f"  Scoring Method: {result_2['scoring_method']}")
    print(f"  LLM Used: {result_2['llm_used']}")
    print(f"  Processing Time: {result_2['processing_time_ms']}ms")
    
    print(f"\n  📝 Reasoning:")
    print(f"  {result_2['reasoning']}")
    
    print("\n✅ TEST 2 PASSED")

except Exception as e:
    print(f"\n❌ TEST 2 FAILED: {e}")


# Summary
print("\n\n" + "="*70)
print("🎉 AGENT TESTING COMPLETE!")
print("="*70)
print("\n💡 Next Steps:")
print("  1. Check database: psql -U postgres -d supply_chain")
print("  2. Query decisions: SELECT * FROM agent_decisions_log WHERE order_id >= 99990000;")
print("  3. Verify orders updated: SELECT * FROM orders WHERE order_id >= 99990000;")
print("  4. Build REST API: python api/main.py")
print("="*70)
