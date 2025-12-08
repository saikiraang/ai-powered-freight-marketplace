# Table: plant_capacity

**Total Rows:** 19

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| plant_code | character varying | 20 | NO | - |
| plant_name | character varying | 100 | YES | - |
| max_daily_capacity | integer | - | NO | - |
| max_weight_capacity | numeric | - | YES | - |
| current_pending_orders | integer | - | YES | 0 |
| current_total_weight | numeric | - | YES | 0 |
| overall_utilization | numeric | - | YES | - |
| capacity_status | character varying | 20 | YES | - |
| last_updated | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| plant_code | plant_name | max_daily_capacity | max_weight_capacity | current_pending_orders | current_total_weight | overall_utilization | capacity_status | last_updated |
|----------|----------|----------|----------|----------|----------|----------|----------|----------|
| PLANT15 | NULL | 11 | 550.00 | 0 | 0.00 | 0.0000 | AVAILABLE | 2025-12-07 18:09:23.918789+00:00 |
| PLANT17 | NULL | 8 | 400.00 | 0 | 0.00 | 0.0000 | AVAILABLE | 2025-12-07 18:09:23.918789+00:00 |
| PLANT18 | NULL | 111 | 5550.00 | 0 | 0.00 | 0.0000 | AVAILABLE | 2025-12-07 18:09:23.918789+00:00 |
| PLANT05 | NULL | 385 | 19250.00 | 0 | 0.00 | 0.0000 | AVAILABLE | 2025-12-07 18:09:23.918789+00:00 |
| PLANT02 | NULL | 138 | 6900.00 | 0 | 0.00 | 0.0000 | AVAILABLE | 2025-12-07 18:09:23.918789+00:00 |
