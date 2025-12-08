# Table: carriers

**Total Rows:** 10

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| carrier_code | character varying | 50 | NO | - |
| carrier_name | character varying | 100 | NO | - |
| carrier_type | character varying | 50 | YES | - |
| is_active | boolean | - | YES | true |
| created_at | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| carrier_code | carrier_name | carrier_type | is_active | created_at |
|----------|----------|----------|----------|----------|
| V44_3 | Express Freight Services | Multi-Modal | True | 2025-12-07 18:05:16.928900+00:00 |
| V444_0 | Fast Air Cargo | Airline | True | 2025-12-07 18:05:16.928900+00:00 |
| V444_5 | Quick Trucking 5 | Trucking | True | 2025-12-07 18:05:16.928900+00:00 |
| V444_6 | Rail Transport 6 | Rail | True | 2025-12-07 18:05:16.928900+00:00 |
| V444_9 | Ocean Freight 9 | Ocean | True | 2025-12-07 18:05:16.928900+00:00 |
