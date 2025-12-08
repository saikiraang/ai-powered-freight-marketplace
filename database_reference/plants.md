# Table: plants

**Total Rows:** 7

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| plant_code | character varying | 20 | NO | - |
| plant_name | character varying | 100 | NO | - |
| plant_region | character varying | 50 | YES | - |
| country_code | character varying | 3 | YES | - |
| timezone | character varying | 50 | YES | 'UTC'::character varying |
| is_active | boolean | - | YES | true |
| created_at | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| plant_code | plant_name | plant_region | country_code | timezone | is_active | created_at |
|----------|----------|----------|----------|----------|----------|----------|
| PLANT16 | Mumbai Logistics Hub | APAC | IND | UTC | True | 2025-12-07 18:05:16.927005+00:00 |
| PLANT03 | Shanghai Distribution Center | APAC | CHN | UTC | True | 2025-12-07 18:05:16.927005+00:00 |
| PLANT12 | Frankfurt Operations | EMEA | DEU | UTC | True | 2025-12-07 18:05:16.927005+00:00 |
| PLANT08 | Tokyo Warehouse | APAC | JPN | UTC | True | 2025-12-07 18:05:16.927005+00:00 |
| PLANT04 | London Depot | EMEA | GBR | UTC | True | 2025-12-07 18:05:16.927005+00:00 |
