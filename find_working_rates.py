"""
Find actual working carrier rates (not aggregated)
"""
from database.connection import db

print("=" * 70)
print("🔍 FINDING ACTUAL WORKING CARRIER RATES")
print("=" * 70)

# Get REAL rate rows for AIR/DTD
query = """
SELECT 
    rate_id,
    orig_port_cd,
    dest_port_cd,
    carrier,
    mode_dsc,
    svc_cd,
    minm_wgh_qty,
    max_wgh_qty,
    rate,
    minimum_cost,
    tpt_day_cnt
FROM freight_rates
WHERE mode_dsc = 'AIR'
  AND svc_cd = 'DTD'
ORDER BY rate_id
LIMIT 20
"""

results = db.execute_query(query, {})

print(f"\n✅ Found {len(results)} AIR/DTD carrier rates (first 20):")
print("-" * 70)

if results:
    for i, r in enumerate(results[:10], 1):
        print(f"\n{i}. {r['orig_port_cd']} → {r['dest_port_cd']} | Carrier: {r['carrier']}")
        print(f"   Rate ID: {r['rate_id']}")
        print(f"   Weight: {r['minm_wgh_qty']:.0f} - {r['max_wgh_qty']:.0f} kg")
        print(f"   Rate: ${r['rate']:.2f}/kg, Min Cost: ${r.get('minimum_cost', 0):.2f}")
        print(f"   TPT: {r.get('tpt_day_cnt', 0)} days")
    
    # Find one that matches a reasonable weight
    for r in results:
        if r['minm_wgh_qty'] <= 50 <= r['max_wgh_qty']:
            print("\n" + "=" * 70)
            print("✅ FOUND WORKING TEST ORDER:")
            print("=" * 70)
            print(f"""
test_order = {{
    "order_id": 99991001,
    "customer": "V555555_6",
    "plant_code": "PLANT03",
    "origin_port": "{r['orig_port_cd']}",
    "destination_port": "{r['dest_port_cd']}",
    "mode": "{r['mode_dsc']}",
    "service_level": "{r['svc_cd']}",
    "weight": 50.0,
    "unit_quantity": 10,
}}
            """)
            
            # Verify
            verify = """
            SELECT COUNT(*) as count
            FROM freight_rates
            WHERE orig_port_cd = %(o)s
              AND dest_port_cd = %(d)s
              AND mode_dsc = %(m)s
              AND svc_cd = %(s)s
              AND 50.0 BETWEEN minm_wgh_qty AND max_wgh_qty
            """
            check = db.execute_query(verify, {
                'o': r['orig_port_cd'],
                'd': r['dest_port_cd'],
                'm': r['mode_dsc'],
                's': r['svc_cd']
            })
            print(f"\n✅ Verification: {check[0]['count']} carriers available for this order")
            break
    else:
        print("\n⚠️  All rates have weight ranges that don't include 50kg")
        print("   Trying weight=10kg...")
        
        for r in results:
            if r['minm_wgh_qty'] <= 10 <= r['max_wgh_qty']:
                print(f"""
test_order = {{
    "order_id": 99991001,
    "customer": "V555555_6",
    "plant_code": "PLANT03",
    "origin_port": "{r['orig_port_cd']}",
    "destination_port": "{r['dest_port_cd']}",
    "mode": "{r['mode_dsc']}",
    "service_level": "{r['svc_cd']}",
    "weight": 10.0,
    "unit_quantity": 10,
}}
                """)
                break
else:
    print("\n❌ No AIR/DTD rates found at all!")
    
    # Show what exists
    print("\n🔍 What combinations exist?")
    combo = """
    SELECT 
        mode_dsc,
        svc_cd,
        COUNT(*) as count,
        MIN(minm_wgh_qty) as min_w,
        MAX(max_wgh_qty) as max_w
    FROM freight_rates
    GROUP BY mode_dsc, svc_cd
    ORDER BY count DESC
    """
    combos = db.execute_query(combo, {})
    for c in combos:
        print(f"   {c['mode_dsc']:10} {c['svc_cd']:5} → {c['count']:5} rates, Weight: {c['min_w']:.0f}-{c['max_w']:.0f}")

print("\n" + "=" * 70)
