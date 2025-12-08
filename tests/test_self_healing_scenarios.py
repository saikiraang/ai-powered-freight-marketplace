"""
Self-Healing Agent Test Suite - Complete Showcase
Demonstrates autonomous disruption detection and recovery
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import psycopg2
from datetime import datetime, timedelta
from agents.self_healing.agent import SelfHealingAgent
from agents.self_healing.disruption_detector import DisruptionDetector

print("="*80)
print("SELF-HEALING AGENT - COMPREHENSIVE TEST SUITE")
print("="*80)


# ============================================================================
# SETUP: Create Test Data
# ============================================================================

def setup_test_data():
    """Create test orders with various disruption scenarios"""
    print("\n[SETUP] Creating test disruption scenarios...")
    
    conn = psycopg2.connect(
        dbname='supply_chain',
        user='supply_chain_user',
        password='123231',
        host='localhost'
    )
    cur = conn.cursor()
    
    # Clean up previous test data
    cur.execute("DELETE FROM orders WHERE order_id >= 7777770 AND order_id <= 7777779")
    cur.execute("DELETE FROM healing_actions WHERE order_id >= 7777770 AND order_id <= 7777779")
    cur.execute("DELETE FROM notifications WHERE order_id >= 7777770 AND order_id <= 7777779")
    
    # Make carrier V444_6 perform poorly (for carrier delay scenario)
    cur.execute("""
        UPDATE carrier_performance
        SET on_time_rate = 0.45,
            avg_tpt = 15
        WHERE carrier = 'V444_6'
    """)
    
    # Scenario 1: CARRIER DELAY - Carrier has poor performance
    cur.execute("""
        INSERT INTO orders (
            order_id, customer, plant_code, origin_port, destination_port,
            carrier, mode, service_level, weight, tpt, status,
            product_priority, promised_delivery_date, order_date, 
            total_freight_cost, fragile, temperature_controlled
        ) VALUES (
            7777771, 'ACME_Corp', 'PLANT16', 'PORT08', 'PORT09',
            'V444_6', 'AIR', 'DTD', 300, 2, 'in_transit',
            'URGENT', NOW() + INTERVAL '3 days', NOW() - INTERVAL '1 day',
            500, FALSE, FALSE
        )
    """)
    
    # Scenario 2: LATE DELIVERY RISK - Will miss promised date
    promised_date = datetime.now() + timedelta(days=2)
    cur.execute("""
        INSERT INTO orders (
            order_id, customer, plant_code, origin_port, destination_port,
            carrier, mode, weight, tpt, predicted_tpt, status,
            product_priority, promised_delivery_date, order_date,
            total_freight_cost, fragile
        ) VALUES (
            7777772, 'VIP_Customer', 'PLANT16', 'PORT08', 'PORT09',
            'V444_0', 'AIR', 400, 2, 6, 'in_transit',
            'URGENT', %s, NOW(),
            800, TRUE
        )
    """, (promised_date,))
    
    # Scenario 3: HEALTHY ORDER - Should pass all checks
    cur.execute("""
        INSERT INTO orders (
            order_id, customer, plant_code, origin_port, destination_port,
            carrier, mode, weight, tpt, status,
            product_priority, promised_delivery_date, order_date,
            total_freight_cost
        ) VALUES (
            7777773, 'Regular_Customer', 'PLANT16', 'PORT08', 'PORT09',
            'V444_0', 'AIR', 250, 2, 'approved',
            'STANDARD', NOW() + INTERVAL '10 days', NOW(),
            400
        )
    """)
    
    # Scenario 4: TEMPERATURE CONTROLLED - High priority for healing
    cur.execute("""
        INSERT INTO orders (
            order_id, customer, plant_code, origin_port, destination_port,
            carrier, mode, weight, tpt, status,
            product_priority, promised_delivery_date, order_date,
            total_freight_cost, temperature_controlled
        ) VALUES (
            7777774, 'Pharma_Corp', 'PLANT16', 'PORT08', 'PORT09',
            'V444_6', 'AIR', 500, 2, 'in_transit',
            'URGENT', NOW() + INTERVAL '3 days', NOW(),
            1200, TRUE
        )
    """)
    
    conn.commit()
    conn.close()
    
    print("✅ Test scenarios created:")
    print("   7777771: Carrier delay (V444_6 @ 45% on-time)")
    print("   7777772: Late delivery risk (6 days vs 2 days promised)")
    print("   7777773: Healthy order (control)")
    print("   7777774: Temperature controlled + delayed carrier")


# ============================================================================
# TEST 1: Disruption Detection
# ============================================================================

def test_disruption_detection():
    """Test disruption detection capabilities"""
    print("\n" + "="*80)
    print("TEST 1: DISRUPTION DETECTION")
    print("="*80)
    
    detector = DisruptionDetector()
    
    test_orders = [
        ('7777771', 'CARRIER_DELAY'),
        ('7777772', 'DELIVERY_RISK'),
        ('7777773', 'HEALTHY'),
        ('7777774', 'CARRIER_DELAY')
    ]
    
    for order_id, expected in test_orders:
        disruption = detector.check_order(order_id)
        
        if disruption:
            print(f"\n🚨 Order {order_id}: DISRUPTION DETECTED")
            print(f"   Type: {disruption['type']}")
            print(f"   Severity: {disruption['severity']}")
            print(f"   Root Cause: {disruption['root_cause']}")
            status = "✅ PASS" if disruption['type'] == expected else "❌ FAIL"
            print(f"   Expected: {expected} - {status}")
        else:
            print(f"\n✅ Order {order_id}: HEALTHY")
            status = "✅ PASS" if expected == 'HEALTHY' else "❌ FAIL"
            print(f"   Expected: {expected} - {status}")


# Rest of the file... (run tests individually to see full code)

if __name__ == "__main__":
    setup_test_data()
    test_disruption_detection()
    print("\n✅ Test suite ready! Run individual tests as needed.")
