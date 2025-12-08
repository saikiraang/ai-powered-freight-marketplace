"""
MODIFIED ULTIMATE LOADER - Auto-Extract Version
Works with your Excel codes only - NO extra metadata needed!
Automatically extracts plants, ports, carriers from your OrderList data
"""
import pandas as pd
import psycopg2
from psycopg2.extras import execute_batch
from datetime import datetime

# ============================================================================
# CONFIGURATION
# ============================================================================

DB_CONFIG = {
    'dbname': 'supply_chain',
    'user': 'supply_chain_user',
    'password': '123231',  # CHANGE THIS
    'host': 'localhost',
    'port': 5432
}

EXCEL_FILE = '/workspaces/ai-powered-freight-marketplace/Supply_chain_logisitcs_problem.xlsx'

# ============================================================================
# AUTO-EXTRACT REFERENCE DATA
# ============================================================================

def auto_extract_and_seed_reference_tables(conn, cur, excel_file):
    """
    Automatically extract unique codes from Excel and populate reference tables
    No manual metadata needed!
    """
    
    print("\n" + "="*70)
    print("AUTO-EXTRACTING REFERENCE DATA FROM YOUR EXCEL")
    print("="*70)
    
    # Load OrderList to extract unique values
    df = pd.read_excel(excel_file, 'OrderList')
    
    # 1. Extract and insert unique PLANTS
    print("\n🏭 Extracting plants from OrderList...")
    plants = df['Plant Code'].unique()
    print(f"   Found {len(plants)} unique plants: {list(plants)}")
    
    for plant_code in plants:
        # Use code as name (e.g., PLANT16 → "Plant 16")
        plant_name = f"Plant {plant_code.replace('PLANT', '')}"
        cur.execute("""
            INSERT INTO plants (plant_code, plant_name)
            VALUES (%s, %s)
            ON CONFLICT (plant_code) DO NOTHING;
        """, (plant_code, plant_name))
    print(f"   ✅ Inserted {len(plants)} plants")
    
    # 2. Extract and insert unique PORTS (from both origin and destination)
    print("\n🚢 Extracting ports from OrderList...")
    origin_ports = set(df['Origin Port'].dropna().unique())
    dest_ports = set(df['Destination Port'].dropna().unique())
    all_ports = origin_ports | dest_ports
    print(f"   Found {len(all_ports)} unique ports: {list(all_ports)}")
    
    for port_code in all_ports:
        port_name = f"Port {port_code.replace('PORT', '')}"
        cur.execute("""
            INSERT INTO ports (port_code, port_name)
            VALUES (%s, %s)
            ON CONFLICT (port_code) DO NOTHING;
        """, (port_code, port_name))
    print(f"   ✅ Inserted {len(all_ports)} ports")
    
    # 3. Extract and insert unique CARRIERS
    print("\n🚚 Extracting carriers from OrderList...")
    carriers = df['Carrier'].unique()
    print(f"   Found {len(carriers)} unique carriers: {list(carriers[:10])}...")
    
    for carrier_code in carriers:
        carrier_name = carrier_code  # Just use the code as name
        cur.execute("""
            INSERT INTO carriers (carrier_code, carrier_name)
            VALUES (%s, %s)
            ON CONFLICT (carrier_code) DO NOTHING;
        """, (carrier_code, carrier_name))
    print(f"   ✅ Inserted {len(carriers)} carriers")
    
    conn.commit()
    print("\n✅ All reference tables populated from your Excel data!")


# ============================================================================
# PART 1: LOAD EXCEL DATA
# ============================================================================

def load_excel_data(conn, cur):
    """Load all 7 sheets from Excel"""
    
    print("\n" + "="*70)
    print("PART 1: LOADING EXCEL DATA (7 SHEETS)")
    print("="*70)
    
    excel_file = pd.ExcelFile(EXCEL_FILE)
    
    # First, auto-extract reference data
    auto_extract_and_seed_reference_tables(conn, cur, EXCEL_FILE)
    
    # 1. OrderList → orders table
    print("\n1️⃣ Loading orders (OrderList sheet)...")
    df = pd.read_excel(excel_file, 'OrderList')
    df.columns = df.columns.str.lower().str.replace(' ', '_')
    df['order_id'] = df['order_id'].astype(int)
    
    insert_query = """
        INSERT INTO orders (
            order_id, order_date, customer, product_id,
            plant_code, origin_port, destination_port,
            carrier, mode, service_level,
            unit_quantity, weight, tpt,
            ship_ahead_day_count, ship_late_day_count,
            storage_cost_per_unit, total_storage_cost,
            total_freight_cost, total_landed_cost
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                  %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (order_id, order_date) DO NOTHING;
    """
    data = [tuple(row) for row in df.to_numpy()]
    execute_batch(cur, insert_query, data, page_size=1000)
    print(f"   ✅ Loaded {len(df)} orders")
    
    # 2. FreightRates
    print("\n2️⃣ Loading freight_rates (FreightRates sheet)...")
    df = pd.read_excel(excel_file, 'FreightRates')
    insert_query = """
        INSERT INTO freight_rates (
            carrier, orig_port_cd, dest_port_cd,
            minm_wgh_qty, max_wgh_qty, svc_cd,
            minimum_cost, rate, mode_dsc,
            tpt_day_cnt, carrier_type
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT DO NOTHING;
    """
    data = [tuple(row) for row in df.to_numpy()]
    execute_batch(cur, insert_query, data, page_size=500)
    print(f"   ✅ Loaded {len(df)} freight rates")
    
    # 3. WhCosts → warehouse_costs
    print("\n3️⃣ Loading warehouse_costs (WhCosts sheet)...")
    df = pd.read_excel(excel_file, 'WhCosts')
    insert_query = """
        INSERT INTO warehouse_costs (plant_code, cost_per_unit)
        VALUES (%s, %s)
        ON CONFLICT (plant_code) DO UPDATE 
        SET cost_per_unit = EXCLUDED.cost_per_unit;
    """
    data = [tuple(row) for row in df.to_numpy()]
    execute_batch(cur, insert_query, data)
    print(f"   ✅ Loaded {len(df)} warehouse costs")
    
    # 4. WhCapacities → warehouse_capacities
    print("\n4️⃣ Loading warehouse_capacities (WhCapacities sheet)...")
    df = pd.read_excel(excel_file, 'WhCapacities')
    df.columns = ['plant_code', 'daily_capacity']
    insert_query = """
        INSERT INTO warehouse_capacities (plant_code, daily_capacity)
        VALUES (%s, %s)
        ON CONFLICT (plant_code) DO UPDATE 
        SET daily_capacity = EXCLUDED.daily_capacity;
    """
    data = [tuple(row) for row in df.to_numpy()]
    execute_batch(cur, insert_query, data)
    print(f"   ✅ Loaded {len(df)} warehouse capacities")
    
    # 5. ProductsPerPlant
    print("\n5️⃣ Loading products_per_plant (ProductsPerPlant sheet)...")
    df = pd.read_excel(excel_file, 'ProductsPerPlant')
    insert_query = """
        INSERT INTO products_per_plant (plant_code, product_id)
        VALUES (%s, %s)
        ON CONFLICT (plant_code, product_id) DO NOTHING;
    """
    data = [tuple(row) for row in df.to_numpy()]
    execute_batch(cur, insert_query, data, page_size=500)
    print(f"   ✅ Loaded {len(df)} product-plant mappings")
    
    # 6. VmiCustomers
    print("\n6️⃣ Loading vmi_customers (VmiCustomers sheet)...")
    df = pd.read_excel(excel_file, 'VmiCustomers')
    insert_query = """
        INSERT INTO vmi_customers (plant_code, customer)
        VALUES (%s, %s)
        ON CONFLICT (plant_code, customer) DO NOTHING;
    """
    data = [tuple(row) for row in df.to_numpy()]
    execute_batch(cur, insert_query, data)
    print(f"   ✅ Loaded {len(df)} VMI assignments")
    
    # 7. PlantPorts
    print("\n7️⃣ Loading plant_ports (PlantPorts sheet)...")
    df = pd.read_excel(excel_file, 'PlantPorts')
    insert_query = """
        INSERT INTO plant_ports (plant_code, port)
        VALUES (%s, %s)
        ON CONFLICT (plant_code, port) DO NOTHING;
    """
    data = [tuple(row) for row in df.to_numpy()]
    execute_batch(cur, insert_query, data)
    print(f"   ✅ Loaded {len(df)} plant-port mappings")
    
    conn.commit()


# ============================================================================
# PART 2: INITIALIZE AGENT TABLES FROM HISTORICAL DATA
# ============================================================================

def initialize_agent_tables(conn, cur):
    """Calculate and populate agent tracking tables from historical orders"""
    
    print("\n" + "="*70)
    print("PART 2: INITIALIZING AGENT TABLES FROM HISTORICAL DATA")
    print("="*70)
    
    # 1. Initialize plant_capacity from warehouse_capacities + current load
    print("\n1️⃣ Initializing plant_capacity with real-time metrics...")
    cur.execute("""
        INSERT INTO plant_capacity (
            plant_code, 
            max_daily_capacity, 
            max_weight_capacity,
            current_pending_orders,
            current_total_weight,
            overall_utilization,
            capacity_status
        )
        SELECT 
            wc.plant_code,
            wc.daily_capacity as max_daily_capacity,
            wc.daily_capacity * 50.0 as max_weight_capacity,
            0 as current_pending_orders,
            0 as current_total_weight,
            0.0 as overall_utilization,
            'AVAILABLE' as capacity_status
        FROM warehouse_capacities wc
        ON CONFLICT (plant_code) DO UPDATE
        SET max_daily_capacity = EXCLUDED.max_daily_capacity,
            max_weight_capacity = EXCLUDED.max_weight_capacity;
    """)
    rows = cur.rowcount
    print(f"   ✅ Initialized {rows} plant capacity records")
    
    # 2. Calculate plant_performance from orders
    print("\n2️⃣ Calculating plant_performance from historical orders...")
    cur.execute("""
        INSERT INTO plant_performance (
            plant_code, origin_port, destination_port, mode,
            total_orders, successful_orders, on_time_rate, avg_cost, avg_tpt, std_tpt
        )
        SELECT 
            plant_code,
            origin_port,
            destination_port,
            mode,
            COUNT(*) as total_orders,
            COUNT(*) as successful_orders,
            ROUND(1.0 - (SUM(CASE WHEN ship_late_day_count > 0 THEN 1 ELSE 0 END)::numeric / COUNT(*)), 4) as on_time_rate,
            ROUND(AVG(total_freight_cost), 2) as avg_cost,
            ROUND(AVG(tpt), 2) as avg_tpt,
            ROUND(STDDEV(tpt), 2) as std_tpt
        FROM orders
        WHERE plant_code IS NOT NULL
        GROUP BY plant_code, origin_port, destination_port, mode
        HAVING COUNT(*) >= 10
        ON CONFLICT (plant_code, origin_port, destination_port, mode) DO UPDATE
        SET total_orders = EXCLUDED.total_orders,
            on_time_rate = EXCLUDED.on_time_rate,
            avg_cost = EXCLUDED.avg_cost,
            avg_tpt = EXCLUDED.avg_tpt,
            last_updated = NOW();
    """)
    rows = cur.rowcount
    print(f"   ✅ Calculated {rows} plant-route performance records")
    
    # 3. Calculate carrier_performance from orders
    print("\n3️⃣ Calculating carrier_performance from historical orders...")
    cur.execute("""
        INSERT INTO carrier_performance (
            carrier, mode, origin_port, destination_port, service_level,
            total_orders, on_time_orders, on_time_rate, avg_freight_rate, avg_tpt
        )
        SELECT 
            carrier,
            mode,
            origin_port,
            destination_port,
            service_level,
            COUNT(*) as total_orders,
            SUM(CASE WHEN ship_late_day_count = 0 THEN 1 ELSE 0 END) as on_time_orders,
            ROUND(SUM(CASE WHEN ship_late_day_count = 0 THEN 1 ELSE 0 END)::numeric / COUNT(*), 4) as on_time_rate,
            ROUND(AVG(total_freight_cost / NULLIF(weight, 0)), 4) as avg_freight_rate,
            ROUND(AVG(tpt), 2) as avg_tpt
        FROM orders
        WHERE carrier IS NOT NULL AND weight > 0
        GROUP BY carrier, mode, origin_port, destination_port, service_level
        HAVING COUNT(*) >= 5
        ON CONFLICT (carrier, mode, origin_port, destination_port, service_level) DO UPDATE
        SET total_orders = EXCLUDED.total_orders,
            on_time_rate = EXCLUDED.on_time_rate,
            avg_tpt = EXCLUDED.avg_tpt,
            last_updated = NOW();
    """)
    rows = cur.rowcount
    print(f"   ✅ Calculated {rows} carrier performance records")
    
    # 4. Calculate customer_plant_affinity
    print("\n4️⃣ Calculating customer_plant_affinity from historical orders...")
    cur.execute("""
        INSERT INTO customer_plant_affinity (
            customer, plant_code,
            total_orders, successful_orders, success_rate,
            avg_delivery_days, avg_cost, affinity_score,
            preferred_plant, last_order_date
        )
        SELECT 
            customer,
            plant_code,
            COUNT(*) as total_orders,
            COUNT(*) as successful_orders,
            1.0 as success_rate,
            ROUND(AVG(tpt), 2) as avg_delivery_days,
            ROUND(AVG(total_landed_cost), 2) as avg_cost,
            ROUND(
                (LEAST(COUNT(*)::numeric / 1000.0, 1.0) * 0.5) +
                ((1.0 - (SUM(CASE WHEN ship_late_day_count > 0 THEN 1 ELSE 0 END)::numeric / COUNT(*))) * 0.5),
                4
            ) as affinity_score,
            false as preferred_plant,
            MAX(order_date::date) as last_order_date
        FROM orders
        WHERE customer IS NOT NULL AND plant_code IS NOT NULL
        GROUP BY customer, plant_code
        HAVING COUNT(*) >= 3
        ON CONFLICT (customer, plant_code) DO UPDATE
        SET total_orders = EXCLUDED.total_orders,
            affinity_score = EXCLUDED.affinity_score,
            last_order_date = EXCLUDED.last_order_date,
            last_updated = NOW();
    """)
    rows = cur.rowcount
    print(f"   ✅ Calculated {rows} customer-plant affinity records")
    
    # 5. Mark preferred plants (highest affinity per customer)
    print("\n5️⃣ Marking preferred plants for each customer...")
    cur.execute("""
        WITH ranked_plants AS (
            SELECT 
                customer,
                plant_code,
                affinity_score,
                ROW_NUMBER() OVER (PARTITION BY customer ORDER BY affinity_score DESC) as rank
            FROM customer_plant_affinity
        )
        UPDATE customer_plant_affinity cpa
        SET preferred_plant = true
        FROM ranked_plants rp
        WHERE cpa.customer = rp.customer 
          AND cpa.plant_code = rp.plant_code
          AND rp.rank = 1;
    """)
    rows = cur.rowcount
    print(f"   ✅ Marked {rows} preferred plants")
    
    conn.commit()


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main execution function"""
    
    print("\n" + "="*70)
    print("🚀 MODIFIED ULTIMATE LOADER (AUTO-EXTRACT VERSION)")
    print("Works with your Excel codes only - NO extra metadata needed!")
    print("="*70)
    
    print("\n🔌 Connecting to PostgreSQL...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        print("✅ Connected successfully!")
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("\n💡 Make sure:")
        print("   1. PostgreSQL is running")
        print("   2. Database 'supply_chain' exists")
        print("   3. Password in DB_CONFIG is correct")
        return
    
    try:
        # Part 1: Load Excel data (includes auto-extracting reference data)
        load_excel_data(conn, cur)
        
        # Part 2: Initialize agent tables
        initialize_agent_tables(conn, cur)
        
        # Final summary
        print("\n" + "="*70)
        print("📊 FINAL DATABASE SUMMARY")
        print("="*70)
        
        cur.execute("""
            SELECT 
                'orders' as table_name, COUNT(*) as row_count FROM orders
            UNION ALL
            SELECT 'freight_rates', COUNT(*) FROM freight_rates
            UNION ALL
            SELECT 'warehouse_costs', COUNT(*) FROM warehouse_costs
            UNION ALL
            SELECT 'warehouse_capacities', COUNT(*) FROM warehouse_capacities
            UNION ALL
            SELECT 'products_per_plant', COUNT(*) FROM products_per_plant
            UNION ALL
            SELECT 'vmi_customers', COUNT(*) FROM vmi_customers
            UNION ALL
            SELECT 'plant_ports', COUNT(*) FROM plant_ports
            UNION ALL
            SELECT 'plants', COUNT(*) FROM plants
            UNION ALL
            SELECT 'ports', COUNT(*) FROM ports
            UNION ALL
            SELECT 'carriers', COUNT(*) FROM carriers
            UNION ALL
            SELECT 'plant_capacity', COUNT(*) FROM plant_capacity
            UNION ALL
            SELECT 'plant_performance', COUNT(*) FROM plant_performance
            UNION ALL
            SELECT 'carrier_performance', COUNT(*) FROM carrier_performance
            UNION ALL
            SELECT 'customer_plant_affinity', COUNT(*) FROM customer_plant_affinity;
        """)
        
        print("\n📋 Table Row Counts:")
        for row in cur.fetchall():
            print(f"   {row[0]:30} : {row[1]:,} rows")
        
        # Show sample insights
        print("\n" + "="*70)
        print("🎯 SAMPLE INSIGHTS")
        print("="*70)
        
        # Sample plants
        print("\n🏭 Sample Plants:")
        cur.execute("SELECT plant_code, plant_name FROM plants LIMIT 5;")
        for row in cur.fetchall():
            print(f"   {row[0]}: {row[1]}")
        
        # Sample ports
        print("\n🚢 Sample Ports:")
        cur.execute("SELECT port_code, port_name FROM ports LIMIT 5;")
        for row in cur.fetchall():
            print(f"   {row[0]}: {row[1]}")
        
        # Top performing plants
        print("\n🏆 Top 3 Performing Plants (by on-time rate):")
        cur.execute("""
            SELECT plant_code, mode, on_time_rate, total_orders
            FROM plant_performance
            ORDER BY on_time_rate DESC, total_orders DESC
            LIMIT 3;
        """)
        for row in cur.fetchall():
            print(f"   {row[0]} ({row[1]}): {row[2]*100:.1f}% on-time, {row[3]} orders")
        
        print("\n✅ ALL DATA LOADED SUCCESSFULLY!")
        print("Your freight marketplace database is ready! 🎓")
        print("\n💡 Next steps:")
        print("   1. Verify data: psql -U postgres -d supply_chain")
        print("   2. Check views: SELECT * FROM plant_overview;")
        print("   3. Connect your LangGraph agents!")
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()