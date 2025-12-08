from agents.carrier_selection.agent import CarrierSelectionAgent
from utils.logger import setup_logger

logger = setup_logger("test_carrier_agent", "INFO")

print("=" * 70)
print("🚚 TESTING CARRIER SELECTION AGENT")
print("=" * 70)

agent = CarrierSelectionAgent(enable_checkpointing=False)

# ✅ Using AIR/DTD which has 171 carriers available
test_order = {
    "order_id": 99991001,
    "customer": "V555555_6",
    "plant_code": "PLANT03",
    "origin_port": "PORT04",
    "destination_port": "PORT09",
    "mode": "AIR",              # ← Changed to AIR
    "service_level": "DTD",     # ← Changed to DTD
    "weight": 25.0,             # ← Using a small weight that fits in range
    "unit_quantity": 10,
}

print("\nOrder context:", test_order)

try:
    result = agent.select_carrier(test_order)
    print("\n🎯 RESULT")
    for k, v in result.items():
        if k != 'alternatives':  # Skip printing all alternatives
            print(f"  {k}: {v}")
    
    if result.get('alternatives'):
        print(f"\n  🔄 Top 3 Alternatives:")
        for i, alt in enumerate(result['alternatives'][:3], 1):
            print(f"    {i}. {alt.get('carrier', 'N/A')}")
    
    print("\n✅ Carrier agent test passed")
except Exception as e:
    print(f"\n❌ Carrier agent test failed: {e}")
