# Table: carrier_performance

**Total Rows:** 29

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| performance_id | integer | - | NO | nextval('carrier_performance_performance_id_seq'::regclass) |
| carrier | character varying | 50 | NO | - |
| mode | character varying | 20 | NO | - |
| origin_port | character varying | 20 | YES | - |
| destination_port | character varying | 20 | YES | - |
| service_level | character varying | 20 | YES | - |
| total_orders | integer | - | YES | 0 |
| on_time_orders | integer | - | YES | 0 |
| on_time_rate | numeric | - | YES | - |
| avg_freight_rate | numeric | - | YES | - |
| avg_tpt | numeric | - | YES | - |
| last_updated | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| performance_id | carrier | mode | origin_port | destination_port | service_level | total_orders | on_time_orders | on_time_rate | avg_freight_rate | avg_tpt | last_updated |
|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|
| 3 | V444_4 | AIR | PORT04 | PORT09 | DTP | 224 | 224 | 1.0000 | 0.8236 | 1.34 | 2025-12-07 18:09:23.918789+00:00 |
| 4 | V444_4 | TRUCK | PORT04 | PORT09 | DTD | 59 | 53 | 0.8983 | 1.4925 | 2.17 | 2025-12-07 18:09:23.918789+00:00 |
| 2 | V44_3 | TRUCK | PORT09 | PORT09 | CRF | 66 | 2850 | 0.9242 | NULL | 1.00 | 2025-12-07 18:09:23.918789+00:00 |
| 6 | V444_8 | TRUCK | PORT04 | PORT09 | DTD | 308 | 260 | 0.8442 | 0.0611 | 3.03 | 2025-12-07 18:09:23.918789+00:00 |
| 7 | V444_8 | RAIL | PORT04 | PORT09 | DTP | 8 | 8 | 1.0000 | 0.0620 | 5.25 | 2025-12-07 18:09:23.918789+00:00 |
