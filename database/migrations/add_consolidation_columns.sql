-- ============================================================================
-- Migration: Add Consolidation Support to Orders Table
-- Date: 2025-12-08
-- Description: Adds columns needed for consolidation agent
-- ============================================================================

BEGIN;

-- Add consolidation_group_id column
ALTER TABLE orders 
ADD COLUMN IF NOT EXISTS consolidation_group_id VARCHAR(50);

-- Add product_priority column
ALTER TABLE orders 
ADD COLUMN IF NOT EXISTS product_priority VARCHAR(20) DEFAULT 'STANDARD';

-- Add consolidation_decision column
ALTER TABLE orders 
ADD COLUMN IF NOT EXISTS consolidation_decision VARCHAR(20);

-- Add consolidation_agent_confidence column
ALTER TABLE orders 
ADD COLUMN IF NOT EXISTS consolidation_agent_confidence NUMERIC(3,2);

-- Add indexes for performance
CREATE INDEX IF NOT EXISTS idx_orders_consolidation 
ON orders(consolidation_group_id) 
WHERE consolidation_group_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_consolidation_search 
ON orders(customer, destination_port, service_level, status, order_date) 
WHERE status = 'pending' AND consolidation_group_id IS NULL;

-- Add constraint for product_priority
ALTER TABLE orders
ADD CONSTRAINT chk_product_priority 
CHECK (product_priority IN ('URGENT', 'HIGH', 'STANDARD', 'LOW'));

-- Add constraint for consolidation_decision
ALTER TABLE orders
ADD CONSTRAINT chk_consolidation_decision 
CHECK (consolidation_decision IN ('CONSOLIDATED', 'SKIPPED', 'PENDING', NULL));

COMMIT;

-- Verify migration
SELECT 
    column_name, 
    data_type, 
    character_maximum_length,
    column_default,
    is_nullable
FROM information_schema.columns 
WHERE table_name = 'orders' 
  AND column_name IN (
      'consolidation_group_id', 
      'product_priority', 
      'consolidation_decision',
      'consolidation_agent_confidence'
  )
ORDER BY column_name;

-- Show sample data
SELECT 
    order_id,
    customer,
    destination_port,
    consolidation_group_id,
    product_priority,
    consolidation_decision,
    status
FROM orders
LIMIT 5;
