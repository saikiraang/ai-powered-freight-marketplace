"""
Deep debug of freight_rates table
"""
from database.connection import db

print("=" * 70)
print("🔍 DEBUGGING FREIGHT_RATES TABLE")
print("=" * 70)

# Check 1: Total row count
query1 = "SELECT COUNT(*) as total FROM freight_rates"
result1 = db.execute_query(query1, {})
print(f"\n1. Total rows in freight_rates: {result1[0]['total']}")

# Check 2: Column names
query2 = """
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = 'freight_rates'
ORDER BY ordinal_position
"""
result2 = db.execute_query(query2, {})
print(f"\n2. Table columns:")
for col in result2:
    print(f"   - {col['column_name']:20} ({col['data_type']})")

# Check 3: Get ANY 5 rows
query3 = "SELECT * FROM freight_rates LIMIT 5"
result3 = db.execute_query(query3, {})
print(f"\n3. Sample rows: {len(result3)} found")
if result3:
    print("\nFirst row keys:", list(result3[0].keys()))
    print("\nFirst row values:")
    for k, v in result3[0].items():
        print(f"   {k}: {v}")

# Check 4: Count by mode/service
query4 = """
SELECT 
    mode_dsc,
    svc_cd,
    COUNT(*) as cnt
FROM freight_rates
GROUP BY mode_dsc, svc_cd
ORDER BY cnt DESC
"""
result4 = db.execute_query(query4, {})
print(f"\n4. Rates by mode/service:")
for r in result4:
    print(f"   {r['mode_dsc']:10} {r['svc_cd']:5} → {r['cnt']} rates")

# Check 5: Try getting rates with explicit mode/service
query5 = """
SELECT 
    rate_id,
    carrier,
    orig_port_cd,
    dest_port_cd,
    mode_dsc,
    svc_cd,
    minm_wgh_qty,
    max_wgh_qty
FROM freight_rates
WHERE mode_dsc = 'AIR'
  AND svc_cd = 'DTD'
LIMIT 5
"""
result5 = db.execute_query(query5, {})
print(f"\n5. AIR/DTD rates with WHERE clause: {len(result5)} found")
if result5:
    for r in result5:
        print(f"   {r['orig_port_cd']} → {r['dest_port_cd']}: {r['carrier']}, "
              f"Weight: {r['minm_wgh_qty']}-{r['max_wgh_qty']}")

# Check 6: Maybe there are NULL values?
query6 = """
SELECT 
    COUNT(*) FILTER (WHERE mode_dsc IS NULL) as null_mode,
    COUNT(*) FILTER (WHERE svc_cd IS NULL) as null_svc,
    COUNT(*) FILTER (WHERE orig_port_cd IS NULL) as null_origin,
    COUNT(*) FILTER (WHERE dest_port_cd IS NULL) as null_dest
FROM freight_rates
"""
result6 = db.execute_query(query6, {})
print(f"\n6. NULL value counts:")
print(f"   mode_dsc NULL: {result6[0]['null_mode']}")
print(f"   svc_cd NULL: {result6[0]['null_svc']}")
print(f"   orig_port_cd NULL: {result6[0]['null_origin']}")
print(f"   dest_port_cd NULL: {result6[0]['null_dest']}")

# Check 7: Maybe column names are different?
query7 = """
SELECT *
FROM freight_rates
LIMIT 1
"""
result7 = db.execute_query(query7, {})
if result7:
    print(f"\n7. Actual column names in result:")
    for key in result7[0].keys():
        print(f"   - '{key}'")

print("\n" + "=" * 70)
