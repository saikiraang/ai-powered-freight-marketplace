# Table: consolidation_groups

**Total Rows:** 2

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| consolidation_group_id | character varying | 50 | NO | - |
| customer | character varying | 100 | NO | - |
| destination_port | character varying | 20 | NO | - |
| service_level | character varying | 20 | NO | - |
| mode | character varying | 20 | NO | - |
| total_orders | integer | - | NO | - |
| total_weight | numeric | - | NO | - |
| total_volume | numeric | - | YES | - |
| standalone_cost | numeric | - | NO | - |
| consolidated_cost | numeric | - | NO | - |
| savings | numeric | - | NO | - |
| savings_percentage | numeric | - | NO | - |
| decision_method | character varying | 50 | YES | 'consolidation_agent'::character varying |
| decision_reasoning | text | - | YES | - |
| llm_confidence | numeric | - | YES | - |
| status | character varying | 20 | YES | 'pending'::character varying |
| created_at | timestamp with time zone | - | YES | now() |
| executed_at | timestamp with time zone | - | YES | - |
| shipped_at | timestamp with time zone | - | YES | - |
| delivered_at | timestamp with time zone | - | YES | - |

## Sample Data (First 5 Rows)

| consolidation_group_id | customer | destination_port | service_level | mode | total_orders | total_weight | total_volume | standalone_cost | consolidated_cost | savings | savings_percentage | decision_method | decision_reasoning | llm_confidence | status | created_at | executed_at | shipped_at | delivered_at |
|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|----------|
| CONSOL_16A3CD94ED66 | TEST_CUSTOMER_A | PORT09 | DTD | AIR | 3 | 120.00 | NULL | 260.00 | 208.00 | 52.00 | 20.00 | consolidation_agent_openai | Strong consolidation opportunity: 20.0% savings wi | 0.85 | pending | 2025-12-08 13:19:15.925129+00:00 | NULL | NULL | NULL |
| CONSOL_B4A27E6A002A | TEST_CUSTOMER_B | PORT05 | CRF | TRUCK | 2 | 180.00 | NULL | 360.00 | 288.00 | 72.00 | 20.00 | consolidation_agent_openai | Strong consolidation opportunity: 20.0% savings wi | 0.85 | pending | 2025-12-08 13:19:16.009503+00:00 | NULL | NULL | NULL |
