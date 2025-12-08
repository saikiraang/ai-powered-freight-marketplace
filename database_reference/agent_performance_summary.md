# Table: agent_performance_summary

**Total Rows:** 3

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| agent_name | character varying | 100 | YES | - |
| decision_type | character varying | 50 | YES | - |
| total_decisions | bigint | - | YES | - |
| avg_confidence | numeric | - | YES | - |
| avg_processing_ms | numeric | - | YES | - |
| approved_count | bigint | - | YES | - |
| rejected_count | bigint | - | YES | - |

## Sample Data (First 5 Rows)

| agent_name | decision_type | total_decisions | avg_confidence | avg_processing_ms | approved_count | rejected_count |
|----------|----------|----------|----------|----------|----------|----------|
| carrier_selection_agent | carrier_selection | 1 | 0.4271 | 0.00 | 1 | 0 |
| consolidation_agent | consolidation | 5 | 0.8500 | 0.00 | 0 | 0 |
| plant_coordinator_hybrid_agent | plant_selection | 4 | 0.7788 | NULL | 4 | 0 |
