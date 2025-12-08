# Table: orders

**Total Rows:** 9222

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| order_id | bigint | - | NO | - |
| order_date | timestamp with time zone | - | NO | now() |
| customer | character varying | 100 | NO | - |
| product_id | integer | - | YES | - |
| plant_code | character varying | 20 | YES | - |
| origin_port | character varying | 20 | YES | - |
| destination_port | character varying | 20 | NO | - |
| carrier | character varying | 50 | YES | - |
| mode | character varying | 20 | YES | - |
| service_level | character varying | 20 | YES | - |
| unit_quantity | integer | - | YES | 0 |
| weight | numeric | - | NO | - |
| tpt | integer | - | YES | - |
| ship_ahead_day_count | integer | - | YES | 0 |
| ship_late_day_count | integer | - | YES | 0 |
| storage_cost_per_unit | numeric | - | YES | - |
| total_storage_cost | numeric | - | YES | - |
| total_freight_cost | numeric | - | YES | - |
| total_landed_cost | numeric | - | YES | - |
| currency | character varying | 3 | YES | 'USD'::character varying |
| promised_delivery_date | timestamp with time zone | - | YES | - |
| actual_delivery_date | timestamp with time zone | - | YES | - |
| status | character varying | 20 | YES | 'pending'::character varying |
| predicted_freight_cost | numeric | - | YES | - |
| predicted_tpt | numeric | - | YES | - |
| predicted_delay_probability | numeric | - | YES | - |
| risk_score | numeric | - | YES | - |
| risk_bucket | character varying | 10 | YES | - |
| ml_assessment_date | timestamp with time zone | - | YES | - |
| plant_selected_by | character varying | 50 | YES | - |
| plant_selection_reason | text | - | YES | - |
| routing_optimization_applied | boolean | - | YES | false |
| created_at | timestamp with time zone | - | YES | now() |
| updated_at | timestamp with time zone | - | YES | now() |
| consolidation_group_id | character varying | 50 | YES | - |
| product_priority | character varying | 20 | YES | 'STANDARD'::character varying |
| consolidation_decision | character varying | 20 | YES | - |
| consolidation_agent_confidence | numeric | - | YES | - |
| deleted_at | timestamp with time zone | - | YES | - |
| deleted_by | character varying | 50 | YES | - |
| fragile | boolean | - | YES | false |
| temperature_controlled | boolean | - | YES | false |

## Sample Data (First 5 Rows)

| order_id | order_date | customer | product_id | plant_code | origin_port | destination_port | carrier | mode | service_level | unit_quantity | weight | tpt | ship_ahead_day_count | ship_late_day_count | storage_cost_per_unit | total_storage_cost | total_freight_cost | total_landed_cost | currency | promised_delivery_date | actual_delivery_date | status | predicted_freight_cost | predicted_tpt | predicted_delay_probability | risk_score | risk_bucket | ml_assessment_date | plant_selected_by | plant_selection_reason | routing_optimization_applied | created_at | updated_at | consolidation_group_id | product_priority | consolidation_decision | consolidation_agent_confidence | deleted_at | deleted_by | fragile | temperature_controlled |
|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|
| 1447296446 | 2013-05-26 15:51:00+00:00 | V55555_53 | 1700106 | PLANT16 | PORT09 | PORT09 | V44_3 | AIR | CRF | 808 | 14.30 | 1 | 0 | 0 | 1.919808 | 1551.20 | 14.30 | 1565.50 | USD | NULL | NULL | pending | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL | False | 2025-12-07 18:09:22.193304+00:00 | 2025-12-07 18:09:22.193304+00:00 | NULL | STANDARD | NULL | NULL | NULL | NULL | False | False |
| 1447158014 | 2013-05-20 14:47:00+00:00 | V55555_53 | 1700106 | PLANT16 | PORT09 | PORT09 | V44_3 | TRUCK | CRF | 3188 | 87.94 | 1 | 0 | 0 | 1.919808 | 6120.35 | 87.94 | 6208.29 | USD | NULL | NULL | pending | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL | False | 2025-12-07 18:09:22.193304+00:00 | 2025-12-07 18:09:22.193304+00:00 | NULL | STANDARD | NULL | NULL | NULL | NULL | False | False |
| 1447138898 | 2013-05-20 20:58:00+00:00 | V55555_53 | 1700106 | PLANT16 | PORT09 | PORT09 | V44_3 | TRUCK | CRF | 2331 | 61.20 | 1 | 0 | 0 | 1.919808 | 4475.07 | 61.20 | 4536.27 | USD | NULL | NULL | pending | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL | False | 2025-12-07 18:09:22.193304+00:00 | 2025-12-07 18:09:22.193304+00:00 | NULL | STANDARD | NULL | NULL | NULL | NULL | False | False |
| 1447363527 | 2013-05-20 12:57:00+00:00 | V55555_53 | 1700106 | PLANT16 | PORT09 | PORT09 | V44_3 | TRUCK | CRF | 847 | 16.16 | 1 | 1 | 0 | 1.919808 | 1626.08 | 16.16 | 1642.24 | USD | NULL | NULL | pending | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL | False | 2025-12-07 18:09:22.193304+00:00 | 2025-12-07 18:09:22.193304+00:00 | NULL | STANDARD | NULL | NULL | NULL | NULL | False | False |
| 1447363980 | 2013-05-22 18:38:00+00:00 | V55555_53 | 1700106 | PLANT16 | PORT09 | PORT09 | V44_3 | TRUCK | CRF | 2163 | 52.34 | 1 | 0 | 0 | 1.919808 | 4152.54 | 52.34 | 4204.88 | USD | NULL | NULL | pending | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL | False | 2025-12-07 18:09:22.193304+00:00 | 2025-12-07 18:09:22.193304+00:00 | NULL | STANDARD | NULL | NULL | NULL | NULL | False | False |
