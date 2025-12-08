# export_db_schema_and_data.py
"""
Export complete database schema and sample data to files for reference
"""
import psycopg2
from psycopg2.extras import RealDictCursor
import json
from pathlib import Path

conn = psycopg2.connect(
    dbname='supply_chain',
    user='supply_chain_user',
    password='123231',
    host='localhost'
)

# Create reference directory
ref_dir = Path('database_reference')
ref_dir.mkdir(exist_ok=True)

cur = conn.cursor(cursor_factory=RealDictCursor)

# Get all tables
cur.execute("""
    SELECT table_name 
    FROM information_schema.tables 
    WHERE table_schema = 'public'
    ORDER BY table_name
""")
tables = [row['table_name'] for row in cur.fetchall()]

print("="*70)
print("EXPORTING DATABASE SCHEMA AND SAMPLE DATA")
print("="*70)

# Export schema and data for each table
for table in tables:
    print(f"\n📋 Processing table: {table}")
    
    # Get column information
    cur.execute("""
        SELECT 
            column_name,
            data_type,
            character_maximum_length,
            is_nullable,
            column_default
        FROM information_schema.columns
        WHERE table_name = %s
        ORDER BY ordinal_position
    """, (table,))
    
    columns = cur.fetchall()
    
    # Get sample data (first 5 rows)
    try:
        cur.execute(f"SELECT * FROM {table} LIMIT 5")
        sample_data = cur.fetchall()
        row_count = len(sample_data)
    except Exception as e:
        sample_data = []
        row_count = 0
        print(f"  ⚠️  Could not fetch data: {e}")
    
    # Get total row count
    try:
        cur.execute(f"SELECT COUNT(*) as count FROM {table}")
        total_rows = cur.fetchone()['count']
    except:
        total_rows = 0
    
    # Create markdown file for this table
    md_file = ref_dir / f"{table}.md"
    
    with open(md_file, 'w') as f:
        f.write(f"# Table: {table}\n\n")
        f.write(f"**Total Rows:** {total_rows}\n\n")
        
        # Schema section
        f.write("## Schema\n\n")
        f.write("| Column Name | Data Type | Max Length | Nullable | Default |\n")
        f.write("|------------|-----------|------------|----------|----------|\n")
        
        for col in columns:
            name = col['column_name']
            dtype = col['data_type']
            max_len = col['character_maximum_length'] or '-'
            nullable = 'YES' if col['is_nullable'] == 'YES' else 'NO'
            default = col['column_default'] or '-'
            f.write(f"| {name} | {dtype} | {max_len} | {nullable} | {default} |\n")
        
        # Sample data section
        f.write(f"\n## Sample Data (First 5 Rows)\n\n")
        
        if sample_data:
            # Write as markdown table
            col_names = list(sample_data[0].keys())
            f.write("| " + " | ".join(col_names) + " |\n")
            f.write("|" + "|".join(["-" * 10 for _ in col_names]) + "|\n")
            
            for row in sample_data:
                values = [str(row[col])[:50] if row[col] is not None else 'NULL' for col in col_names]
                f.write("| " + " | ".join(values) + " |\n")
        else:
            f.write("*No data available*\n")
    
    print(f"  ✓ Exported to {md_file}")

# Create summary index file
index_file = ref_dir / 'README.md'
with open(index_file, 'w') as f:
    f.write("# Database Reference Documentation\n\n")
    f.write("Generated from supply_chain database\n\n")
    f.write("## Tables\n\n")
    
    for table in tables:
        # Get row count
        try:
            cur.execute(f"SELECT COUNT(*) as count FROM {table}")
            count = cur.fetchone()['count']
        except:
            count = 0
        
        f.write(f"- [{table}]({table}.md) - {count} rows\n")

print(f"\n✅ Created index: {index_file}")

# Also create a JSON export for easy reference
json_file = ref_dir / 'database_summary.json'
summary = {}

for table in tables:
    cur.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_name = %s
        ORDER BY ordinal_position
    """, (table,))
    
    columns = {row['column_name']: row['data_type'] for row in cur.fetchall()}
    
    try:
        cur.execute(f"SELECT COUNT(*) as count FROM {table}")
        count = cur.fetchone()['count']
    except:
        count = 0
    
    summary[table] = {
        'row_count': count,
        'columns': columns
    }

with open(json_file, 'w') as f:
    json.dump(summary, f, indent=2)

print(f"✅ Created JSON summary: {json_file}")

conn.close()

print("\n" + "="*70)
print("DATABASE EXPORT COMPLETE")
print("="*70)
print(f"\nCheck the '{ref_dir}/' folder for:")
print("  - Individual table documentation (.md files)")
print("  - README.md (index of all tables)")
print("  - database_summary.json (quick reference)")
print("\n")
