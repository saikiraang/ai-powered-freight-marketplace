"""
Test carrier query directly without agent
"""
from database.queries import CarrierQueries
from database.connection import db

print("=" * 70)
print("🔍 TESTING CARRIER QUERY DIRECTLY")
print("=" * 70)

# Test parameters
origin = "PORT04"
dest = "PORT09"
mode = "AIR"
service_level = "DTD"
weight = 25.0

print(f"\nQuery parameters:")
print(f"  Origin: {origin}")
print(f"  Dest: {dest}")
print(f"  Mode: {mode}")
print(f"  Service: {service_level}")
print(f"  Weight: {weight}")

# Test the query directly
print("\n📊 Testing get_candidate_rates()...")
try:
    results = CarrierQueries.get_candidate_rates(
        origin_port=origin,
        dest_port=dest,
        mode=mode,
        service_level=service_level,
        weight=weight
    )
    
    print(f"\n✅ Query returned {len(results)} results")
    
    if results:
        print("\n📦 First 3 carrier rates:")
        for i, rate in enumerate(results[:3], 1):
            print(f"\n{i}. Carrier: {rate['carrier']}")
            print(f"   Rate ID: {rate['rate_id']}")
            print(f"   Rate: ${rate['rate']:.2f}")
            print(f"   Min Cost: ${rate['minimum_cost']:.2f}")
            print(f"   TPT: {rate['tpt_day_cnt']} days")
            print(f"   Weight Range: {rate['minm_wgh_qty']:.0f} - {rate['max_wgh_qty']:.0f}")
    else:
        print("\n❌ No results returned")
        
        # Try to debug why
        print("\n🔍 Let's check if the data exists...")
        
        # Check 1: Does this lane exist at all?
        query1 = """
        SELECT COUNT(*) as count
        FROM freight_rates
        WHERE orig_port_cd = %(origin)s
          AND dest_port_cd = %(dest)s
          AND mode_dsc = %(mode)s
          AND svc_cd = %(svc)s
        """
        result1 = db.execute_query(query1, {
            'origin': origin,
            'dest': dest,
            'mode': mode,
            'svc': service_level  # ← Fixed
        })
        print(f"\n   Rates for this lane (ignoring weight): {result1[0]['count']}")
        
        # Check 2: What weight ranges exist?
        query2 = """
        SELECT 
            MIN(minm_wgh_qty) as min_weight,
            MAX(max_wgh_qty) as max_weight,
            COUNT(*) as count
        FROM freight_rates
        WHERE orig_port_cd = %(origin)s
          AND dest_port_cd = %(dest)s
          AND mode_dsc = %(mode)s
          AND svc_cd = %(svc)s
        """
        result2 = db.execute_query(query2, {
            'origin': origin,
            'dest': dest,
            'mode': mode,
            'svc': service_level  # ← Fixed
        })
        if result2 and result2[0]['count'] > 0:
            print(f"   Weight range in DB: {result2[0]['min_weight']:.0f} - {result2[0]['max_weight']:.0f}")
            print(f"   Your test weight: {weight}")
            
        # Check 3: Sample rates with their exact weight ranges
        query3 = """
        SELECT 
            carrier,
            minm_wgh_qty,
            max_wgh_qty,
            rate,
            CASE 
                WHEN %(weight)s BETWEEN minm_wgh_qty AND max_wgh_qty THEN 'MATCH'
                ELSE 'NO MATCH'
            END as weight_match
        FROM freight_rates
        WHERE orig_port_cd = %(origin)s
          AND dest_port_cd = %(dest)s
          AND mode_dsc = %(mode)s
          AND svc_cd = %(svc)s
        LIMIT 10
        """
        result3 = db.execute_query(query3, {
            'origin': origin,
            'dest': dest,
            'mode': mode,
            'svc': service_level,  # ← Fixed
            'weight': weight
        })
        
        if result3:
            print(f"\n   Sample rates (showing weight match):")
            for r in result3:
                match = "✅" if r['weight_match'] == 'MATCH' else "❌"
                print(f"   {match} {r['carrier']}: Weight {r['minm_wgh_qty']:.0f}-{r['max_wgh_qty']:.0f}, Rate ${r['rate']:.2f}")
        
        # Check 4: Test the exact WHERE clause
        print("\n🔍 Testing exact WHERE clause from get_candidate_rates...")
        query4 = """
        SELECT COUNT(*) as count
        FROM freight_rates fr
        WHERE fr.orig_port_cd = %(origin)s
          AND fr.dest_port_cd = %(dest)s
          AND fr.mode_dsc = %(mode)s
          AND fr.svc_cd = %(svc)s
          AND %(w)s BETWEEN fr.minm_wgh_qty AND fr.max_wgh_qty
        """
        result4 = db.execute_query(query4, {
            'origin': origin,
            'dest': dest,
            'mode': mode,
            'svc': service_level,  # ← Fixed
            'w': weight
        })
        print(f"   Exact WHERE clause matches: {result4[0]['count']} rates")

except Exception as e:
    print(f"\n❌ Query failed with error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
