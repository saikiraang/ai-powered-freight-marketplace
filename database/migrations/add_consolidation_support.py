"""
Add consolidation support to orders table
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from database.connection import db

print("=" * 70)
print("🔧 Adding Consolidation Columns to Orders Table")
print("=" * 70)

# SQL statements to add columns
migrations = [
    {
        "name": "Add consolidation_group_id column",
        "sql": """
        ALTER TABLE orders 
        ADD COLUMN IF NOT EXISTS consolidation_group_id VARCHAR(50);
        """
    },
    {
        "name": "Add product_priority column",
        "sql": """
        ALTER TABLE orders 
        ADD COLUMN IF NOT EXISTS product_priority VARCHAR(20) DEFAULT 'STANDARD';
        """
    },
    {
        "name": "Add consolidation_decision column",
        "sql": """
        ALTER TABLE orders 
        ADD COLUMN IF NOT EXISTS consolidation_decision VARCHAR(20);
        """
    },
    {
        "name": "Add consolidation_agent_confidence column",
        "sql": """
        ALTER TABLE orders 
        ADD COLUMN IF NOT EXISTS consolidation_agent_confidence NUMERIC(3,2);
        """
    },
    {
        "name": "Create index on consolidation_group_id",
        "sql": """
        CREATE INDEX IF NOT EXISTS idx_orders_consolidation 
        ON orders(consolidation_group_id) 
        WHERE consolidation_group_id IS NOT NULL;
        """
    },
    {
        "name": "Create composite index for consolidation search",
        "sql": """
        CREATE INDEX IF NOT EXISTS idx_consolidation_search 
        ON orders(customer, destination_port, service_level, status, order_date) 
        WHERE status = 'pending';
        """
    }
]

# Execute migrations
success_count = 0
error_count = 0

for migration in migrations:
    print(f"\n🔄 {migration['name']}...")
    try:
        db.execute_insert(migration['sql'], {})
        print(f"   ✅ Success")
        success_count += 1
    except Exception as e:
        print(f"   ❌ Error: {e}")
        error_count += 1

print("\n" + "=" * 70)
print(f"✅ Migration Complete: {success_count} successful, {error_count} errors")
print("=" * 70)

# Verify columns were added
print("\n🔍 Verifying columns...")
try:
    verify_query = """
    SELECT 
        column_name, 
        data_type, 
        column_default,
        is_nullable
    FROM information_schema.columns 
    WHERE table_name = 'orders' 
      AND column_name IN (
          'consolidation_group_id', 
          'product_priority', 
          'consolidation_decision',
          'consolidation_agent_confidence'
      )
    ORDER BY column_name;
    """
    
    results = db.execute_query(verify_query, {})
    
    if results:
        print("\n✅ Columns found:")
        for row in results:
            print(f"   - {row['column_name']}: {row['data_type']} (default: {row['column_default']})")
    else:
        print("❌ No columns found! Migration may have failed.")
        
except Exception as e:
    print(f"❌ Verification error: {e}")

print("\n" + "=" * 70)
