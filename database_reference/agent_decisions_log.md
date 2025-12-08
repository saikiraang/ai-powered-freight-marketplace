# Table: agent_decisions_log

**Total Rows:** 10

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| log_id | integer | - | NO | nextval('agent_decisions_log_log_id_seq'::regclass) |
| order_id | bigint | - | NO | - |
| agent_name | character varying | 100 | YES | - |
| agent_version | character varying | 20 | YES | - |
| decision_type | character varying | 50 | YES | - |
| decision_result | character varying | 50 | YES | - |
| decision_value | character varying | 200 | YES | - |
| reasoning_method | character varying | 50 | YES | - |
| reasoning_text | text | - | YES | - |
| confidence | numeric | - | YES | - |
| alternatives_considered | jsonb | - | YES | - |
| processing_time_ms | integer | - | YES | - |
| timestamp | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

| log_id | order_id | agent_name | agent_version | decision_type | decision_result | decision_value | reasoning_method | reasoning_text | confidence | alternatives_considered | processing_time_ms | timestamp |
|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|
| 1 | 99990001 | plant_coordinator_hybrid_agent | v3.0 | plant_selection | APPROVED | PLANT03 | llm_override | Shanghai Distribution Center has a high hybrid sco | 0.9500 | [{'score': 0.8443735751528084, 'plant_code': 'PLAN | NULL | 2025-12-07 19:19:00.893057+00:00 |
| 2 | 99990002 | plant_coordinator_hybrid_agent | v3.0 | plant_selection | APPROVED | PLANT12 | rule_primary | Selected PLANT12 with highest hybrid score (0.730) | 0.7302 | [{'score': 0.5152767421686433, 'plant_code': 'PLAN | NULL | 2025-12-07 19:19:01.989503+00:00 |
| 3 | 99991001 | carrier_selection_agent | v1.0 | carrier_selection | APPROVED | V444_8 | llm_override | Selected carrier V444_8 with highest hybrid score  | 0.4271 | [{'score': 0.42711873504938525, 'carrier': 'V444_4 | 0 | 2025-12-08 04:37:10.662506+00:00 |
| 4 | 99990001 | plant_coordinator_hybrid_agent | v3.0 | plant_selection | APPROVED | PLANT08 | llm_override | Plant 08 has a perfect on-time delivery rate and i | 0.8500 | [{'score': 0.5030838415238887, 'plant_code': 'PLAN | NULL | 2025-12-08 04:42:07.711947+00:00 |
| 5 | 99990002 | plant_coordinator_hybrid_agent | v3.0 | plant_selection | APPROVED | PLANT04 | rule_primary | Selected PLANT04 with highest hybrid score (0.585) | 0.5850 | [{'score': 0.3644880764297036, 'plant_code': 'PLAN | NULL | 2025-12-08 04:42:08.799653+00:00 |
