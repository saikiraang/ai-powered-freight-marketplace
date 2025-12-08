# Table: ml_predictions

**Total Rows:** 0

## Schema

| Column Name | Data Type | Max Length | Nullable | Default |
|------------|-----------|------------|----------|----------|
| prediction_id | integer | - | NO | nextval('ml_predictions_prediction_id_seq'::regclass) |
| order_id | bigint | - | NO | - |
| prediction_type | character varying | 50 | NO | - |
| predicted_value | numeric | - | YES | - |
| confidence_lower | numeric | - | YES | - |
| confidence_upper | numeric | - | YES | - |
| prediction_confidence | numeric | - | YES | - |
| model_name | character varying | 100 | YES | - |
| model_version | character varying | 20 | YES | - |
| features_used | jsonb | - | YES | - |
| actual_value | numeric | - | YES | - |
| prediction_error | numeric | - | YES | - |
| prediction_timestamp | timestamp with time zone | - | YES | now() |

## Sample Data (First 5 Rows)

*No data available*
