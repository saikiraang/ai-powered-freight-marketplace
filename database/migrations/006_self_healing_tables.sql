-- ============================================================================
-- Self-Healing Agent Tables (Fixed - No Foreign Keys)
-- ============================================================================

-- Table: healing_actions
-- Stores all self-healing actions and their outcomes
CREATE TABLE IF NOT EXISTS healing_actions (
    healing_id SERIAL PRIMARY KEY,
    order_id BIGINT NOT NULL,
    disruption_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    recovery_action VARCHAR(100) NOT NULL,
    recovery_details JSONB,
    healing_status VARCHAR(20) NOT NULL,
    detected_at TIMESTAMP WITH TIME ZONE NOT NULL,
    resolved_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    CHECK (healing_status IN ('SUCCESS', 'FAILED', 'PARTIAL', 'PENDING'))
);

-- Table: notifications
-- Stores notifications sent to stakeholders
CREATE TABLE IF NOT EXISTS notifications (
    notification_id SERIAL PRIMARY KEY,
    order_id BIGINT,
    notification_type VARCHAR(50) NOT NULL,
    message TEXT NOT NULL,
    details JSONB,
    severity VARCHAR(20) DEFAULT 'INFO',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    is_read BOOLEAN DEFAULT FALSE,
    read_at TIMESTAMP WITH TIME ZONE,
    
    CHECK (severity IN ('INFO', 'WARNING', 'ERROR', 'CRITICAL'))
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_healing_order_id ON healing_actions(order_id);
CREATE INDEX IF NOT EXISTS idx_healing_detected_at ON healing_actions(detected_at DESC);
CREATE INDEX IF NOT EXISTS idx_healing_type ON healing_actions(disruption_type);
CREATE INDEX IF NOT EXISTS idx_healing_status ON healing_actions(healing_status);

CREATE INDEX IF NOT EXISTS idx_notifications_order_id ON notifications(order_id);
CREATE INDEX IF NOT EXISTS idx_notifications_created_at ON notifications(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_unread ON notifications(is_read) WHERE is_read = FALSE;

-- Grant permissions
GRANT SELECT, INSERT, UPDATE ON healing_actions TO supply_chain_user;
GRANT SELECT, INSERT, UPDATE ON notifications TO supply_chain_user;
GRANT USAGE, SELECT ON SEQUENCE healing_actions_healing_id_seq TO supply_chain_user;
GRANT USAGE, SELECT ON SEQUENCE notifications_notification_id_seq TO supply_chain_user;

-- Comments
COMMENT ON TABLE healing_actions IS 'Records all self-healing actions taken by the system';
COMMENT ON TABLE notifications IS 'Stores notifications for users about healing actions and disruptions';

COMMENT ON COLUMN healing_actions.disruption_type IS 'Type of disruption: CARRIER_DELAY, PORT_CONGESTION, etc.';
COMMENT ON COLUMN healing_actions.recovery_action IS 'Action taken: CARRIER_REPLACEMENT, REROUTE, etc.';
COMMENT ON COLUMN healing_actions.recovery_details IS 'JSON details of the recovery including old/new values';
