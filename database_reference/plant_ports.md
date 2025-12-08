# Table: plant_ports

**Total Rows:** 22

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| id | integer | - | NO | nextval('plant_ports_id_seq'::regclass) |
| plant_code | character varying | 20 | NO | - |
| port | character varying | 20 | NO | - |
| created_at | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| id | plant_code | port | created_at |
|----------|----------|----------|----------|
| 1 | PLANT01 | PORT01 | 2025-12-07 18:09:22.193304+00:00 |
| 2 | PLANT01 | PORT02 | 2025-12-07 18:09:22.193304+00:00 |
| 3 | PLANT02 | PORT03 | 2025-12-07 18:09:22.193304+00:00 |
| 4 | PLANT03 | PORT04 | 2025-12-07 18:09:22.193304+00:00 |
| 5 | PLANT04 | PORT05 | 2025-12-07 18:09:22.193304+00:00 |
