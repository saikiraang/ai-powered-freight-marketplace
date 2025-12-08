"""
Insert test orders into database
"""
import psycopg2
from datetime import datetime

conn = psycopg2.connect(
    host="localhost",
    port=5432,
    database="supply_chain",
    user="supply_chain_user",
    password="123231"
)

cursor = conn.cursor()

test_orders = [
    (99990001, datetime.now(), 'V555555_6', 'PORT09', 'TRUCK', 'CRF', 450.0, 100, 1000, 'pending'),
    (99990002, datetime.now(), 'V555555_9', 'PORT04', 'AIR', 'DTD', 150.0, 50, 2000, 'pending')
]

for order in test_orders:
    try:
        cursor.execute("""
            INSERT INTO orders (order_id, order_date, customer, destination_port, mode, service_level, weight, unit_quantity, product_id, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (order_id, order_date) DO NOTHING
        """, order)
        print(f"✅ Inserted order {order[0]}")
    except Exception as e:
        print(f"❌ Failed to insert order {order[0]}: {e}")

conn.commit()
cursor.close()
conn.close()

print("\n✅ All test orders inserted!")
