# Table: ports

**Total Rows:** 4

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| port_code | character varying | 20 | NO | - |
| port_name | character varying | 100 | NO | - |
| country_code | character varying | 3 | YES | - |
| port_type | character varying | 20 | YES | - |
| is_active | boolean | - | YES | true |
| created_at | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| port_code | port_name | country_code | port_type | is_active | created_at |
|----------|----------|----------|----------|----------|----------|
| PORT09 | Los Angeles Port | USA | SEA | True | 2025-12-07 18:05:16.928089+00:00 |
| PORT04 | Shanghai Port | CHN | SEA | True | 2025-12-07 18:05:16.928089+00:00 |
| PORT05 | Port 05 | USA | SEA | True | 2025-12-07 18:05:16.928089+00:00 |
| PORT01 | Rotterdam Port | NLD | SEA | True | 2025-12-07 18:05:16.928089+00:00 |
