"""
Check freight_rates table data
"""
from database.connection import db

print("=" * 70)
print("🔍 CHECKING FREIGHT_RATES TABLE")
print("=" * 70)

# Query 1: Lane summary
query1 = """
SELECT 
    orig_port_cd, 
    dest_port_cd, 
    mode_dsc, 
    svc_cd, 
    COUNT(*) as rate_count,
    MIN(minm_wgh_qty) as min_weight,
    MAX(max_wgh_qty) as max_weight
FROM freight_rates
GROUP BY orig_port_cd, dest_port_cd, mode_dsc, svc_cd
ORDER BY rate_count DESC
LIMIT 20;
"""

print("\n📊 Available Lanes:")
print("-" * 70)
results1 = db.execute_query(query1, {})
for row in results1:
    print(f"{row['orig_port_cd']:8} → {row['dest_port_cd']:8} | {row['mode_dsc']:6} | {row['svc_cd']:4} | "
          f"{row['rate_count']:2} carriers | Weight: {row['min_weight']:6.0f} - {row['max_weight']:8.0f}")

# Query 2: Sample rates for TRUCK/CRF
query2 = """
SELECT 
    orig_port_cd,
    dest_port_cd,
    carrier,
    mode_dsc,
    svc_cd,
    minm_wgh_qty,
    max_wgh_qty,
    rate,
    minimum_cost
FROM freight_rates
WHERE mode_dsc = 'TRUCK'
  AND svc_cd = 'CRF'
LIMIT 10;
"""

print("\n📦 Sample TRUCK/CRF Rates:")
print("-" * 70)
results2 = db.execute_query(query2, {})
if results2:
    for row in results2:
        print(f"{row['orig_port_cd']:8} → {row['dest_port_cd']:8} | {row['carrier']:10} | "
              f"Weight: {row['minm_wgh_qty']:6.0f}-{row['max_wgh_qty']:8.0f} | "
              f"Rate: ${row['rate']:.2f}")
else:
    print("⚠️  No TRUCK/CRF rates found")

# Query 3: Find valid test order
query3 = """
SELECT 
    o.order_id,
    o.plant_code,
    o.origin_port,
    o.destination_port,
    o.carrier,
    o.mode,
    o.service_level,
    o.weight
FROM orders o
WHERE o.carrier IS NOT NULL
  AND o.plant_code IS NOT NULL
  AND o.origin_port IS NOT NULL
  AND o.destination_port IS NOT NULL
ORDER BY o.order_id DESC
LIMIT 5;
"""

print("\n✅ Sample Valid Orders:")
print("-" * 70)
results3 = db.execute_query(query3, {})
if results3:
    for row in results3:
        print(f"Order {row['order_id']}: {row['plant_code']} | {row['origin_port']} → {row['destination_port']} | "
              f"{row['mode']}/{row['service_level']} | {row['weight']}kg | Carrier: {row['carrier']}")
else:
    print("⚠️  No valid orders found")

# Query 4: Check if rates exist for a sample order
if results3:
    sample = results3[0]
    query4 = """
    SELECT COUNT(*) as matching_rates
    FROM freight_rates fr
    WHERE fr.orig_port_cd = %(origin)s
      AND fr.dest_port_cd = %(dest)s
      AND fr.mode_dsc = %(mode)s
      AND fr.svc_cd = %(svc)s
      AND %(weight)s BETWEEN fr.minm_wgh_qty AND fr.max_wgh_qty
    """
    
    result4 = db.execute_query(query4, {
        'origin': sample['origin_port'],
        'dest': sample['destination_port'],
        'mode': sample['mode'],
        'svc': sample['service_level'],
        'weight': float(sample['weight'])
    })
    
    print(f"\n🔍 Matching rates for Order {sample['order_id']}:")
    print(f"   Origin: {sample['origin_port']} → Dest: {sample['destination_port']}")
    print(f"   Mode: {sample['mode']}, Service: {sample['service_level']}, Weight: {sample['weight']}kg")
    print(f"   Found: {result4[0]['matching_rates']} matching carriers")
    
    if result4[0]['matching_rates'] > 0:
        # Get actual carrier details
        query5 = """
        SELECT 
            carrier,
            rate,
            minimum_cost,
            tpt_day_cnt,
            minm_wgh_qty,
            max_wgh_qty
        FROM freight_rates fr
        WHERE fr.orig_port_cd = %(origin)s
          AND fr.dest_port_cd = %(dest)s
          AND fr.mode_dsc = %(mode)s
          AND fr.svc_cd = %(svc)s
          AND %(weight)s BETWEEN fr.minm_wgh_qty AND fr.max_wgh_qty
        LIMIT 5
        """
        
        result5 = db.execute_query(query5, {
            'origin': sample['origin_port'],
            'dest': sample['destination_port'],
            'mode': sample['mode'],
            'svc': sample['service_level'],
            'weight': float(sample['weight'])
        })
        
        print("\n   Available carriers:")
        for carrier in result5:
            print(f"   - {carrier['carrier']}: ${carrier['rate']:.2f}/kg, "
                  f"Min: ${carrier['minimum_cost']:.2f}, TPT: {carrier['tpt_day_cnt']} days")
        
        print("\n✅ Use this order for testing:")
        print(f"""
test_order = {{
    "order_id": 99991001,
    "customer": "V555555_6",
    "plant_code": "{sample['plant_code']}",
    "origin_port": "{sample['origin_port']}",
    "destination_port": "{sample['destination_port']}",
    "mode": "{sample['mode']}",
    "service_level": "{sample['service_level']}",
    "weight": {float(sample['weight'])},
    "unit_quantity": 100,
}}
        """)
    else:
        print("\n⚠️  No matching carriers for this order!")
        print("   This order might have been manually assigned or rates don't match weight range.")

print("\n" + "=" * 70)
