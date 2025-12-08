# Table: freight_rates

**Total Rows:** 1258

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| rate_id | integer | - | NO | nextval('freight_rates_rate_id_seq'::regclass) |
| carrier | character varying | 50 | NO | - |
| orig_port_cd | character varying | 20 | NO | - |
| dest_port_cd | character varying | 20 | NO | - |
| minm_wgh_qty | numeric | - | YES | - |
| max_wgh_qty | numeric | - | YES | - |
| svc_cd | character varying | 20 | YES | - |
| minimum_cost | numeric | - | YES | - |
| rate | numeric | - | YES | - |
| mode_dsc | character varying | 20 | YES | - |
| tpt_day_cnt | integer | - | YES | - |
| carrier_type | character varying | 50 | YES | - |
| created_at | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| rate_id | carrier | orig_port_cd | dest_port_cd | minm_wgh_qty | max_wgh_qty | svc_cd | minimum_cost | rate | mode_dsc | tpt_day_cnt | carrier_type | created_at |
|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|
| 1 | V444_6 | PORT08 | PORT09 | 250.00 | 499.99 | DTD | 43.23 | 0.7132 | AIR    | 2 | V88888888_0 | 2025-12-07 18:09:22.193304+00:00 |
| 2 | V444_6 | PORT08 | PORT09 | 65.00 | 69.99 | DTD | 43.23 | 0.7512 | AIR    | 2 | V88888888_0 | 2025-12-07 18:09:22.193304+00:00 |
| 3 | V444_6 | PORT08 | PORT09 | 60.00 | 64.99 | DTD | 43.23 | 0.7892 | AIR    | 2 | V88888888_0 | 2025-12-07 18:09:22.193304+00:00 |
| 4 | V444_6 | PORT08 | PORT09 | 50.00 | 54.99 | DTD | 43.23 | 0.8272 | AIR    | 2 | V88888888_0 | 2025-12-07 18:09:22.193304+00:00 |
| 5 | V444_6 | PORT08 | PORT09 | 35.00 | 39.99 | DTD | 43.23 | 1.0552 | AIR    | 2 | V88888888_0 | 2025-12-07 18:09:22.193304+00:00 |
