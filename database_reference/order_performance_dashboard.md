# Table: order_performance_dashboard

**Total Rows:** 79

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| plant_code | character varying | 20 | YES | - |
| carrier | character varying | 50 | YES | - |
| mode | character varying | 20 | YES | - |
| total_orders | bigint | - | YES | - |
| avg_tpt | numeric | - | YES | - |
| avg_freight_cost | numeric | - | YES | - |
| avg_landed_cost | numeric | - | YES | - |
| late_orders | bigint | - | YES | - |
| on_time_pct | numeric | - | YES | - |

## Sample Data (First 5 Rows)

| plant_code | carrier | mode | total_orders | avg_tpt | avg_freight_cost | avg_landed_cost | late_orders | on_time_pct |
|----------|----------|----------|----------|----------|----------|----------|----------|----------|
| PLANT01 | NULL | AIR | 3 | NULL | 86.67 | NULL | 0 | 100.00 |
| PLANT02 | NULL | TRUCK | 2 | NULL | 180.00 | NULL | 0 | 100.00 |
| PLANT03 | V444_0 | AIR | 4121 | 1.01 | 1.25 | 2067.09 | 0 | 100.00 |
| PLANT03 | V444_1 | AIR | 1156 | 1.00 | 9.23 | 388.09 | 180 | 84.43 |
| PLANT03 | V444_1 | RAIL | 2 | 3.00 | 17.55 | 1719.88 | 0 | 100.00 |
