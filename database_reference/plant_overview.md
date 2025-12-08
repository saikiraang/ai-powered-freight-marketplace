# Table: plant_overview

**Total Rows:** 7

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| plant_code | character varying | 20 | YES | - |
| plant_name | character varying | 100 | YES | - |
| plant_region | character varying | 50 | YES | - |
| storage_cost | numeric | - | YES | - |
| max_daily_capacity | integer | - | YES | - |
| current_pending_orders | integer | - | YES | - |
| overall_utilization | numeric | - | YES | - |
| capacity_status | character varying | 20 | YES | - |
| total_products | bigint | - | YES | - |
| total_ports | bigint | - | YES | - |

## Sample Data (First 5 Rows)

| plant_code | plant_name | plant_region | storage_cost | max_daily_capacity | current_pending_orders | overall_utilization | capacity_status | total_products | total_ports |
|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|
| PLANT03 | Shanghai Distribution Center | APAC | 0.517502 | 1013 | 1 | 0.0010 | MODERATE | 781 | 1 |
| PLANT04 | London Depot | EMEA | 0.428503 | 554 | 1 | 0.0018 | AVAILABLE | 134 | 1 |
| PLANT08 | Tokyo Warehouse | APAC | 0.522857 | 14 | 1 | 0.0714 | AVAILABLE | 21 | 1 |
| PLANT09 | Plant 09 | NULL | 0.465071 | 11 | 0 | 0.0000 | AVAILABLE | 8 | 1 |
| PLANT12 | Frankfurt Operations | EMEA | 0.773132 | 209 | 1 | 0.0048 | MODERATE | 57 | 1 |
