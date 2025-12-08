"""
Self-Healing Agent - Quick Demo
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from agents.self_healing.agent import SelfHealingAgent

print("="*60)
print("SELF-HEALING AGENT - QUICK DEMO")
print("="*60)

agent = SelfHealingAgent()
print("\n✓ Agent initialized with 4-agent coordination")

result = agent.monitor_and_heal(scan_mode='active_orders')
print(f"\n📊 Monitoring Results:")
print(f"   Disruptions: {result['disruptions_found']}")
print(f"   Auto-Healed: {result['healings_performed']}")

analytics = agent.get_disruption_analytics(days=30)
print(f"\n📈 30-Day Analytics:")
print(f"   Total: {analytics['total_disruptions']}")
print(f"   Success: {analytics['overall_success_rate']:.1%}")
print("\n✅ DEMO COMPLETE\n")
