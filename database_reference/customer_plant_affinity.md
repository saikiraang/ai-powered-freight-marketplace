# Table: customer_plant_affinity

**Total Rows:** 63

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| affinity_id | integer | - | NO | nextval('customer_plant_affinity_affinity_id_seq'::regclass) |
| customer | character varying | 100 | NO | - |
| plant_code | character varying | 20 | NO | - |
| total_orders | integer | - | YES | 0 |
| successful_orders | integer | - | YES | 0 |
| success_rate | numeric | - | YES | - |
| avg_delivery_days | numeric | - | YES | - |
| avg_cost | numeric | - | YES | - |
| affinity_score | numeric | - | YES | - |
| preferred_plant | boolean | - | YES | false |
| last_order_date | date | - | YES | - |
| last_updated | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| affinity_id | customer | plant_code | total_orders | successful_orders | success_rate | avg_delivery_days | avg_cost | affinity_score | preferred_plant | last_order_date | last_updated |
|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|
| 3 | V55555555_5 | PLANT12 | 63 | 63 | 1.0000 | 1.37 | 1505.17 | 0.5315 | False | 2013-05-26 | 2025-12-07 18:09:23.918789+00:00 |
| 4 | V5555_33 | PLANT12 | 59 | 59 | 1.0000 | 1.25 | 280.16 | 0.5295 | False | 2013-05-26 | 2025-12-07 18:09:23.918789+00:00 |
| 9 | V555555_6 | PLANT12 | 6 | 6 | 1.0000 | 1.00 | 238.31 | 0.5030 | False | 2013-05-26 | 2025-12-07 18:09:23.918789+00:00 |
| 18 | V55555_2 | PLANT08 | 4 | 4 | 1.0000 | 1.25 | 388.93 | 0.5020 | False | 2013-05-25 | 2025-12-07 18:09:23.918789+00:00 |
| 21 | V555555555555555_29 | PLANT12 | 3 | 3 | 1.0000 | 1.33 | 214.11 | 0.5015 | False | 2013-05-25 | 2025-12-07 18:09:23.918789+00:00 |
