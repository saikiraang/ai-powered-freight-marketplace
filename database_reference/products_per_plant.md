# Table: products_per_plant

**Total Rows:** 2036

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| id | integer | - | NO | nextval('products_per_plant_id_seq'::regclass) |
| plant_code | character varying | 20 | NO | - |
| product_id | integer | - | NO | - |
| created_at | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| id | plant_code | product_id | created_at |
|----------|----------|----------|----------|
| 1 | PLANT15 | 1698815 | 2025-12-07 18:09:22.193304+00:00 |
| 2 | PLANT17 | 1664419 | 2025-12-07 18:09:22.193304+00:00 |
| 3 | PLANT17 | 1664426 | 2025-12-07 18:09:22.193304+00:00 |
| 4 | PLANT17 | 1672826 | 2025-12-07 18:09:22.193304+00:00 |
| 5 | PLANT17 | 1674916 | 2025-12-07 18:09:22.193304+00:00 |
