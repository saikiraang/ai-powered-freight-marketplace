-- ============================================================================
-- ULTIMATE COMPLETE SCHEMA: Excel Data (7 sheets) + Agent Tables (10 tables)
-- For AI-Based Digital Freight Marketplace Dissertation
-- ============================================================================

-- ============================================================================
-- PART 1: CORE DATA TABLES (From Excel - 7 sheets)
-- ============================================================================

-- 1. ORDERS TABLE (Enhanced with agent fields)
-- From: OrderList sheet (9,215 rows) + Agent tracking fields
CREATE TABLE IF NOT EXISTS orders (
    -- Primary Keys
    order_id BIGINT NOT NULL,
    order_date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- Customer & Product (from Excel)
    customer VARCHAR(100) NOT NULL,
    product_id INTEGER,
    
    -- Routing Information (from Excel)
    plant_code VARCHAR(20),
    origin_port VARCHAR(20),
    destination_port VARCHAR(20) NOT NULL,
    carrier VARCHAR(50),
    mode VARCHAR(20),
    service_level VARCHAR(20),
    
    -- Shipment Details (from Excel)
    unit_quantity INTEGER DEFAULT 0,
    weight NUMERIC(10,2) NOT NULL,
    
    -- Performance Metrics (from Excel)
    tpt INTEGER,
    ship_ahead_day_count INTEGER DEFAULT 0,
    ship_late_day_count INTEGER DEFAULT 0,
    
    -- Cost Information (from Excel)
    storage_cost_per_unit NUMERIC(10,6),
    total_storage_cost NUMERIC(12,2),
    total_freight_cost NUMERIC(12,2),
    total_landed_cost NUMERIC(12,2),
    currency VARCHAR(3) DEFAULT 'USD',
    
    -- Delivery tracking
    promised_delivery_date TIMESTAMPTZ,
    actual_delivery_date TIMESTAMPTZ,
    
    -- Status & Tracking
    status VARCHAR(20) DEFAULT 'pending',
    
    -- ML Predictions (added by agent)
    predicted_freight_cost NUMERIC(10,2),
    predicted_tpt NUMERIC(5,2),
    predicted_delay_probability NUMERIC(5,4),
    risk_score NUMERIC(5,4),
    risk_bucket VARCHAR(10),
    ml_assessment_date TIMESTAMPTZ,
    
    -- Agent Decisions (added by Plant Coordinator)
    plant_selected_by VARCHAR(50),
    plant_selection_reason TEXT,
    routing_optimization_applied BOOLEAN DEFAULT FALSE,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    PRIMARY KEY (order_id, order_date),
    
    -- Constraints
    CONSTRAINT chk_mode CHECK (mode IN ('AIR', 'TRUCK', 'RAIL', 'OCEAN')),
    CONSTRAINT chk_service CHECK (service_level IN ('CRF', 'DTD', 'DTP', 'STD', 'DTD')),
    CONSTRAINT chk_status CHECK (status IN ('pending', 'approved', 'shipped', 'in_transit', 
                                             'delivered', 'failed', 'cancelled'))
);

CREATE INDEX idx_orders_plant ON orders(plant_code);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_destination ON orders(destination_port);
CREATE INDEX idx_orders_carrier ON orders(carrier, mode);
CREATE INDEX idx_orders_date ON orders(order_date DESC);
CREATE INDEX idx_orders_customer ON orders(customer);
CREATE INDEX idx_orders_product ON orders(product_id);


-- 2. FREIGHT RATES TABLE
-- From: FreightRates sheet (1,540 rows)
CREATE TABLE IF NOT EXISTS freight_rates (
    rate_id SERIAL PRIMARY KEY,
    carrier VARCHAR(50) NOT NULL,
    orig_port_cd VARCHAR(20) NOT NULL,
    dest_port_cd VARCHAR(20) NOT NULL,
    minm_wgh_qty NUMERIC(10,2),
    max_wgh_qty NUMERIC(10,2),
    svc_cd VARCHAR(20),
    minimum_cost NUMERIC(10,2),
    rate NUMERIC(10,4),
    mode_dsc VARCHAR(20),
    tpt_day_cnt INTEGER,
    carrier_type VARCHAR(50),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(carrier, orig_port_cd, dest_port_cd, minm_wgh_qty, max_wgh_qty, svc_cd)
);

CREATE INDEX idx_freight_carrier ON freight_rates(carrier);
CREATE INDEX idx_freight_route ON freight_rates(orig_port_cd, dest_port_cd);
CREATE INDEX idx_freight_mode ON freight_rates(mode_dsc);


-- 3. WAREHOUSE COSTS TABLE
-- From: WhCosts sheet (19 rows)
CREATE TABLE IF NOT EXISTS warehouse_costs (
    plant_code VARCHAR(20) PRIMARY KEY,
    cost_per_unit NUMERIC(10,6) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);


-- 4. WAREHOUSE CAPACITIES TABLE (Base data)
-- From: WhCapacities sheet (19 rows)
CREATE TABLE IF NOT EXISTS warehouse_capacities (
    plant_code VARCHAR(20) PRIMARY KEY,
    daily_capacity INTEGER NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);


-- 5. PRODUCTS PER PLANT TABLE
-- From: ProductsPerPlant sheet (2,036 rows)
CREATE TABLE IF NOT EXISTS products_per_plant (
    id SERIAL PRIMARY KEY,
    plant_code VARCHAR(20) NOT NULL,
    product_id INTEGER NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(plant_code, product_id)
);

CREATE INDEX idx_products_plant ON products_per_plant(plant_code);
CREATE INDEX idx_products_product ON products_per_plant(product_id);


-- 6. VMI CUSTOMERS TABLE
-- From: VmiCustomers sheet (14 rows)
CREATE TABLE IF NOT EXISTS vmi_customers (
    id SERIAL PRIMARY KEY,
    plant_code VARCHAR(20) NOT NULL,
    customer VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(plant_code, customer)
);

CREATE INDEX idx_vmi_plant ON vmi_customers(plant_code);
CREATE INDEX idx_vmi_customer ON vmi_customers(customer);


-- 7. PLANT PORTS TABLE
-- From: PlantPorts sheet (22 rows)
CREATE TABLE IF NOT EXISTS plant_ports (
    id SERIAL PRIMARY KEY,
    plant_code VARCHAR(20) NOT NULL,
    port VARCHAR(20) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(plant_code, port)
);

CREATE INDEX idx_plant_ports_plant ON plant_ports(plant_code);
CREATE INDEX idx_plant_ports_port ON plant_ports(port);


-- ============================================================================
-- PART 2: AGENT TRACKING TABLES (For AI System)
-- ============================================================================

-- 8. PLANTS TABLE (Master Reference with metadata)
CREATE TABLE IF NOT EXISTS plants (
    plant_code VARCHAR(20) PRIMARY KEY,
    plant_name VARCHAR(100) NOT NULL,
    plant_region VARCHAR(50),
    country_code VARCHAR(3),
    timezone VARCHAR(50) DEFAULT 'UTC',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);


-- 9. PLANT CAPACITY TABLE (Real-time Load Tracking)
-- Dynamic capacity monitoring by agents
CREATE TABLE IF NOT EXISTS plant_capacity (
    plant_code VARCHAR(20) PRIMARY KEY,
    plant_name VARCHAR(100),
    
    -- Capacity Limits
    max_daily_capacity INTEGER NOT NULL,
    max_weight_capacity NUMERIC(10,2),
    
    -- Current Status (updated in real-time by agents)
    current_pending_orders INTEGER DEFAULT 0,
    current_total_weight NUMERIC(10,2) DEFAULT 0,
    
    -- Utilization (auto-calculated)
    overall_utilization NUMERIC(5,4),
    capacity_status VARCHAR(20),
    
    last_updated TIMESTAMPTZ DEFAULT NOW(),
    
    CONSTRAINT chk_capacity_positive CHECK (max_daily_capacity > 0),
    CONSTRAINT chk_capacity_status CHECK (capacity_status IN ('AVAILABLE', 'MODERATE', 'HIGH', 'OVERLOAD'))
);


-- 10. PLANT PERFORMANCE TABLE (Historical Metrics)
-- Calculated from historical orders
CREATE TABLE IF NOT EXISTS plant_performance (
    performance_id SERIAL PRIMARY KEY,
    plant_code VARCHAR(20) NOT NULL,
    origin_port VARCHAR(20),
    destination_port VARCHAR(20),
    mode VARCHAR(20),
    
    -- Performance Metrics
    total_orders INTEGER DEFAULT 0,
    successful_orders INTEGER DEFAULT 0,
    on_time_rate NUMERIC(5,4),
    avg_cost NUMERIC(10,2),
    avg_tpt NUMERIC(5,2),
    std_tpt NUMERIC(5,2),
    
    last_updated TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(plant_code, origin_port, destination_port, mode)
);

CREATE INDEX idx_plant_perf_plant ON plant_performance(plant_code);


-- 11. PORTS TABLE (Master Reference)
CREATE TABLE IF NOT EXISTS ports (
    port_code VARCHAR(20) PRIMARY KEY,
    port_name VARCHAR(100) NOT NULL,
    country_code VARCHAR(3),
    port_type VARCHAR(20),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);


-- 12. CARRIERS TABLE (Master Reference)
CREATE TABLE IF NOT EXISTS carriers (
    carrier_code VARCHAR(50) PRIMARY KEY,
    carrier_name VARCHAR(100) NOT NULL,
    carrier_type VARCHAR(50),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);


-- 13. CARRIER PERFORMANCE TABLE (Historical Metrics)
CREATE TABLE IF NOT EXISTS carrier_performance (
    performance_id SERIAL PRIMARY KEY,
    carrier VARCHAR(50) NOT NULL,
    mode VARCHAR(20) NOT NULL,
    origin_port VARCHAR(20),
    destination_port VARCHAR(20),
    service_level VARCHAR(20),
    
    -- Performance Metrics
    total_orders INTEGER DEFAULT 0,
    on_time_orders INTEGER DEFAULT 0,
    on_time_rate NUMERIC(5,4),
    avg_freight_rate NUMERIC(10,4),
    avg_tpt NUMERIC(5,2),
    
    last_updated TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(carrier, mode, origin_port, destination_port, service_level)
);

CREATE INDEX idx_carrier_perf_carrier ON carrier_performance(carrier);


-- 14. AGENT DECISIONS LOG TABLE (Audit Trail)
-- Tracks all agent decisions for transparency
CREATE TABLE IF NOT EXISTS agent_decisions_log (
    log_id SERIAL PRIMARY KEY,
    order_id BIGINT NOT NULL,
    
    -- Agent Info
    agent_name VARCHAR(100),
    agent_version VARCHAR(20),
    
    -- Decision Details
    decision_type VARCHAR(50),
    decision_result VARCHAR(50),
    decision_value VARCHAR(200),
    
    -- Reasoning
    reasoning_method VARCHAR(50),
    reasoning_text TEXT,
    confidence NUMERIC(5,4),
    
    -- Alternatives
    alternatives_considered JSONB,
    
    -- Performance
    processing_time_ms INTEGER,
    
    timestamp TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_log_order ON agent_decisions_log(order_id);
CREATE INDEX idx_log_agent ON agent_decisions_log(agent_name);
CREATE INDEX idx_log_timestamp ON agent_decisions_log(timestamp DESC);
CREATE INDEX idx_log_decision_type ON agent_decisions_log(decision_type);


-- 15. ML PREDICTIONS TABLE (ML Model Outputs)
CREATE TABLE IF NOT EXISTS ml_predictions (
    prediction_id SERIAL PRIMARY KEY,
    order_id BIGINT NOT NULL,
    prediction_type VARCHAR(50) NOT NULL,
    
    -- Prediction Values
    predicted_value NUMERIC(10,4),
    confidence_lower NUMERIC(10,4),
    confidence_upper NUMERIC(10,4),
    prediction_confidence NUMERIC(5,4),
    
    -- Model Metadata
    model_name VARCHAR(100),
    model_version VARCHAR(20),
    features_used JSONB,
    
    -- Validation (filled after order completes)
    actual_value NUMERIC(10,4),
    prediction_error NUMERIC(10,4),
    
    prediction_timestamp TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_ml_pred_order ON ml_predictions(order_id);
CREATE INDEX idx_ml_pred_type ON ml_predictions(prediction_type);
CREATE INDEX idx_ml_pred_model ON ml_predictions(model_name);


-- 16. CUSTOMER PLANT AFFINITY TABLE (Customer Preferences)
CREATE TABLE IF NOT EXISTS customer_plant_affinity (
    affinity_id SERIAL PRIMARY KEY,
    customer VARCHAR(100) NOT NULL,
    plant_code VARCHAR(20) NOT NULL,
    
    -- Historical Metrics
    total_orders INTEGER DEFAULT 0,
    successful_orders INTEGER DEFAULT 0,
    success_rate NUMERIC(5,4),
    avg_delivery_days NUMERIC(5,2),
    avg_cost NUMERIC(10,2),
    
    -- Affinity Score (0-1)
    affinity_score NUMERIC(5,4),
    preferred_plant BOOLEAN DEFAULT FALSE,
    
    last_order_date DATE,
    last_updated TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(customer, plant_code)
);

CREATE INDEX idx_affinity_customer ON customer_plant_affinity(customer);
CREATE INDEX idx_affinity_plant ON customer_plant_affinity(plant_code);
CREATE INDEX idx_affinity_score ON customer_plant_affinity(affinity_score DESC);


-- ============================================================================
-- PART 3: SEED DATA
-- ============================================================================

-- Seed Plants
INSERT INTO plants (plant_code, plant_name, plant_region, country_code) VALUES
('PLANT16', 'Mumbai Logistics Hub', 'APAC', 'IND'),
('PLANT03', 'Shanghai Distribution Center', 'APAC', 'CHN'),
('PLANT12', 'Frankfurt Operations', 'EMEA', 'DEU'),
('PLANT08', 'Tokyo Warehouse', 'APAC', 'JPN'),
('PLANT04', 'London Depot', 'EMEA', 'GBR')
ON CONFLICT (plant_code) DO NOTHING;

-- Seed Ports
INSERT INTO ports (port_code, port_name, country_code, port_type) VALUES
('PORT09', 'Los Angeles Port', 'USA', 'SEA'),
('PORT04', 'Shanghai Port', 'CHN', 'SEA'),
('PORT05', 'Port 05', 'USA', 'SEA'),
('PORT01', 'Rotterdam Port', 'NLD', 'SEA')
ON CONFLICT (port_code) DO NOTHING;

-- Seed Carriers
INSERT INTO carriers (carrier_code, carrier_name, carrier_type) VALUES
('V44_3', 'Express Freight Services', 'Multi-Modal'),
('V444_0', 'Fast Air Cargo', 'Airline'),
('V444_5', 'Quick Trucking 5', 'Trucking'),
('V444_6', 'Rail Transport 6', 'Rail'),
('V444_9', 'Ocean Freight 9', 'Ocean')
ON CONFLICT (carrier_code) DO NOTHING;

-- Seed Plant Capacity (from WhCapacities + agent fields)
INSERT INTO plant_capacity (plant_code, plant_name, max_daily_capacity, max_weight_capacity, overall_utilization, capacity_status) VALUES
('PLANT16', 'Mumbai Logistics Hub', 500, 15000, 0.60, 'AVAILABLE'),
('PLANT03', 'Shanghai Distribution Center', 10000, 50000, 0.75, 'MODERATE'),
('PLANT12', 'Frankfurt Operations', 400, 12000, 0.80, 'HIGH')
ON CONFLICT (plant_code) DO NOTHING;

-- Seed Plant Performance
INSERT INTO plant_performance (plant_code, origin_port, destination_port, mode, total_orders, successful_orders, on_time_rate, avg_cost, avg_tpt) VALUES
('PLANT16', 'PORT09', 'PORT09', 'AIR', 100, 100, 1.0000, 14.30, 1.0),
('PLANT16', 'PORT09', 'PORT09', 'TRUCK', 3000, 2850, 0.9500, 61.20, 1.0),
('PLANT03', 'PORT04', 'PORT09', 'TRUCK', 5000, 4800, 0.9600, 1800.00, 1.2)
ON CONFLICT (plant_code, origin_port, destination_port, mode) DO NOTHING;

-- Seed Carrier Performance
INSERT INTO carrier_performance (carrier, mode, origin_port, destination_port, service_level, total_orders, on_time_orders, on_time_rate, avg_tpt) VALUES
('V44_3', 'AIR', 'PORT09', 'PORT09', 'CRF', 100, 100, 1.0000, 1.0),
('V44_3', 'TRUCK', 'PORT09', 'PORT09', 'CRF', 3000, 2850, 0.9500, 1.0)
ON CONFLICT (carrier, mode, origin_port, destination_port, service_level) DO NOTHING;


-- ============================================================================
-- PART 4: HELPFUL VIEWS
-- ============================================================================

-- View: Complete Plant Overview
CREATE OR REPLACE VIEW plant_overview AS
SELECT 
    p.plant_code,
    p.plant_name,
    p.plant_region,
    wc.cost_per_unit as storage_cost,
    pc.max_daily_capacity,
    pc.current_pending_orders,
    pc.overall_utilization,
    pc.capacity_status,
    COUNT(DISTINCT ppp.product_id) as total_products,
    COUNT(DISTINCT pp.port) as total_ports
FROM plants p
LEFT JOIN warehouse_costs wc ON p.plant_code = wc.plant_code
LEFT JOIN plant_capacity pc ON p.plant_code = pc.plant_code
LEFT JOIN products_per_plant ppp ON p.plant_code = ppp.plant_code
LEFT JOIN plant_ports pp ON p.plant_code = pp.plant_code
WHERE p.is_active = true
GROUP BY p.plant_code, p.plant_name, p.plant_region, wc.cost_per_unit, 
         pc.max_daily_capacity, pc.current_pending_orders, pc.overall_utilization, pc.capacity_status;


-- View: Agent Performance Summary
CREATE OR REPLACE VIEW agent_performance_summary AS
SELECT 
    agent_name,
    decision_type,
    COUNT(*) as total_decisions,
    ROUND(AVG(confidence), 4) as avg_confidence,
    ROUND(AVG(processing_time_ms), 2) as avg_processing_ms,
    COUNT(CASE WHEN decision_result = 'APPROVED' THEN 1 END) as approved_count,
    COUNT(CASE WHEN decision_result = 'REJECTED' THEN 1 END) as rejected_count
FROM agent_decisions_log
GROUP BY agent_name, decision_type;


-- View: ML Model Accuracy
CREATE OR REPLACE VIEW ml_model_accuracy AS
SELECT 
    model_name,
    prediction_type,
    COUNT(*) as total_predictions,
    COUNT(CASE WHEN actual_value IS NOT NULL THEN 1 END) as validated_predictions,
    ROUND(AVG(prediction_error), 4) as avg_error,
    ROUND(AVG(prediction_confidence), 4) as avg_confidence
FROM ml_predictions
GROUP BY model_name, prediction_type;


-- View: Order Performance Dashboard
CREATE OR REPLACE VIEW order_performance_dashboard AS
SELECT 
    plant_code,
    carrier,
    mode,
    COUNT(*) as total_orders,
    ROUND(AVG(tpt), 2) as avg_tpt,
    ROUND(AVG(total_freight_cost), 2) as avg_freight_cost,
    ROUND(AVG(total_landed_cost), 2) as avg_landed_cost,
    SUM(CASE WHEN ship_late_day_count > 0 THEN 1 ELSE 0 END) as late_orders,
    ROUND(100.0 * SUM(CASE WHEN ship_late_day_count = 0 THEN 1 ELSE 0 END) / COUNT(*), 2) as on_time_pct
FROM orders
GROUP BY plant_code, carrier, mode;


-- ============================================================================
-- VERIFICATION QUERIES
-- ============================================================================

/*
-- Check all tables
SELECT 
    'orders' as table_name, COUNT(*) as row_count FROM orders
UNION ALL
SELECT 'freight_rates', COUNT(*) FROM freight_rates
UNION ALL
SELECT 'warehouse_costs', COUNT(*) FROM warehouse_costs
UNION ALL
SELECT 'warehouse_capacities', COUNT(*) FROM warehouse_capacities
UNION ALL
SELECT 'products_per_plant', COUNT(*) FROM products_per_plant
UNION ALL
SELECT 'vmi_customers', COUNT(*) FROM vmi_customers
UNION ALL
SELECT 'plant_ports', COUNT(*) FROM plant_ports
UNION ALL
SELECT 'plants', COUNT(*) FROM plants
UNION ALL
SELECT 'plant_capacity', COUNT(*) FROM plant_capacity
UNION ALL
SELECT 'plant_performance', COUNT(*) FROM plant_performance
UNION ALL
SELECT 'ports', COUNT(*) FROM ports
UNION ALL
SELECT 'carriers', COUNT(*) FROM carriers
UNION ALL
SELECT 'carrier_performance', COUNT(*) FROM carrier_performance
UNION ALL
SELECT 'agent_decisions_log', COUNT(*) FROM agent_decisions_log
UNION ALL
SELECT 'ml_predictions', COUNT(*) FROM ml_predictions
UNION ALL
SELECT 'customer_plant_affinity', COUNT(*) FROM customer_plant_affinity;

-- Sample views
SELECT * FROM plant_overview;
SELECT * FROM agent_performance_summary;
SELECT * FROM ml_model_accuracy;
SELECT * FROM order_performance_dashboard LIMIT 10;
*/