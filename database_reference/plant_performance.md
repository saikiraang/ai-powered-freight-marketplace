# Table: plant_performance

**Total Rows:** 12

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| performance_id | integer | - | NO | nextval('plant_performance_performance_id_seq'::regclass) |
| plant_code | character varying | 20 | NO | - |
| origin_port | character varying | 20 | YES | - |
| destination_port | character varying | 20 | YES | - |
| mode | character varying | 20 | YES | - |
| total_orders | integer | - | YES | 0 |
| successful_orders | integer | - | YES | 0 |
| on_time_rate | numeric | - | YES | - |
| avg_cost | numeric | - | YES | - |
| avg_tpt | numeric | - | YES | - |
| std_tpt | numeric | - | YES | - |
| last_updated | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| performance_id | plant_code | origin_port | destination_port | mode | total_orders | successful_orders | on_time_rate | avg_cost | avg_tpt | std_tpt | last_updated |
|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|
| 4 | PLANT08 | PORT04 | PORT09 | TRUCK | 14 | 14 | 1.0000 | 7.45 | 2.64 | 1.01 | 2025-12-07 18:09:23.918789+00:00 |
| 5 | PLANT16 | PORT09 | PORT09 | RAIL | 51 | 51 | 0.9020 | 743.68 | 3.04 | 0.28 | 2025-12-07 18:09:23.918789+00:00 |
| 6 | PLANT03 | PORT04 | PORT09 | AIR | 7014 | 7014 | 0.9592 | 77.17 | 1.08 | 0.34 | 2025-12-07 18:09:23.918789+00:00 |
| 3 | PLANT03 | PORT04 | PORT09 | TRUCK | 1483 | 4800 | 0.9386 | 16.18 | 2.48 | NULL | 2025-12-07 18:09:23.918789+00:00 |
| 8 | PLANT08 | PORT04 | PORT09 | AIR | 88 | 88 | 1.0000 | 136.97 | 1.06 | 0.23 | 2025-12-07 18:09:23.918789+00:00 |
