# Table: vmi_customers

**Total Rows:** 14

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| id | integer | - | NO | nextval('vmi_customers_id_seq'::regclass) |
| plant_code | character varying | 20 | NO | - |
| customer | character varying | 100 | NO | - |
| created_at | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| id | plant_code | customer | created_at |
|----------|----------|----------|----------|
| 1 | PLANT02 | V5555555555555_16 | 2025-12-07 18:09:22.193304+00:00 |
| 2 | PLANT02 | V555555555555555_29 | 2025-12-07 18:09:22.193304+00:00 |
| 3 | PLANT02 | V555555555_3 | 2025-12-07 18:09:22.193304+00:00 |
| 4 | PLANT02 | V55555555555555_8 | 2025-12-07 18:09:22.193304+00:00 |
| 5 | PLANT02 | V55555555_9 | 2025-12-07 18:09:22.193304+00:00 |
