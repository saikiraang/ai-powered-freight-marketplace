"""
SQL queries for Plant Coordinator and Carrier Selection Agents
"""
from database.connection import db
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


# ============================================================================
# PLANT SELECTION QUERIES
# ============================================================================

class PlantQueries:
    """Database queries for plant selection"""
    
    @staticmethod
    def get_available_plants(destination_port: str, mode: str, weight: float) -> List[Dict[str, Any]]:
        """
        Get all available plants that can fulfill this order
        
        Args:
            destination_port: Destination port code
            mode: Transportation mode (TRUCK, AIR, etc.)
            weight: Order weight
            
        Returns:
            List of plant dictionaries with capacity and performance metrics
        """
        query = """
            SELECT 
                pc.plant_code,
                p.plant_name,
                pc.max_daily_capacity,
                pc.current_pending_orders,
                pc.overall_utilization,
                pc.capacity_status,
                (pc.max_daily_capacity - pc.current_pending_orders) as available_slots,
                pp.origin_port,
                pp.on_time_rate,
                pp.avg_cost,
                pp.avg_tpt,
                wc.cost_per_unit as storage_cost_per_unit
            FROM plant_capacity pc
            JOIN plants p ON pc.plant_code = p.plant_code
            LEFT JOIN plant_performance pp 
                ON pc.plant_code = pp.plant_code
                AND pp.destination_port = %(destination_port)s
                AND pp.mode = %(mode)s
            LEFT JOIN warehouse_costs wc ON pc.plant_code = wc.plant_code
            WHERE pc.overall_utilization < %(max_utilization)s
              AND pc.capacity_status IN ('AVAILABLE', 'MODERATE', 'HIGH')
              AND p.is_active = TRUE
        """
        
        params = {
            'destination_port': destination_port,
            'mode': mode,
            'max_utilization': 0.95
        }
        
        results = db.execute_query(query, params)
        logger.info(f"Found {len(results)} available plants for {destination_port}")
        return results
    
    @staticmethod
    def get_plant_performance(plant_code: str, destination_port: str, mode: str) -> Optional[Dict[str, Any]]:
        """
        Get historical performance for a specific plant-route
        
        Args:
            plant_code: Plant identifier
            destination_port: Destination port code
            mode: Transportation mode
            
        Returns:
            Dictionary with performance metrics or None
        """
        query = """
            SELECT 
                on_time_rate,
                avg_cost,
                avg_tpt,
                std_tpt,
                total_orders,
                successful_orders
            FROM plant_performance
            WHERE plant_code = %(plant_code)s
              AND destination_port = %(destination_port)s
              AND mode = %(mode)s
        """
        
        results = db.execute_query(query, {
            'plant_code': plant_code,
            'destination_port': destination_port,
            'mode': mode
        })
        
        return results[0] if results else None
    
    @staticmethod
    def get_plant_capacity(plant_code: str) -> Optional[Dict[str, Any]]:
        """
        Get current capacity status for a plant
        
        Args:
            plant_code: Plant identifier
            
        Returns:
            Dictionary with capacity metrics or None
        """
        query = """
            SELECT 
                max_daily_capacity,
                current_pending_orders,
                overall_utilization,
                capacity_status
            FROM plant_capacity
            WHERE plant_code = %(plant_code)s
        """
        
        results = db.execute_query(query, {'plant_code': plant_code})
        return results[0] if results else None
    
    @staticmethod
    def get_carrier_performance(carrier: str, mode: str, destination_port: str = None) -> Optional[Dict[str, Any]]:
        """
        Get carrier reliability metrics
        
        Args:
            carrier: Carrier code
            mode: Transportation mode
            destination_port: Optional destination port filter
            
        Returns:
            Dictionary with carrier performance metrics or None
        """
        query = """
            SELECT 
                on_time_rate,
                avg_freight_rate,
                avg_tpt,
                total_orders
            FROM carrier_performance
            WHERE carrier = %(carrier)s
              AND mode = %(mode)s
        """
        
        params = {'carrier': carrier, 'mode': mode}
        
        if destination_port:
            query += " AND destination_port = %(destination_port)s"
            params['destination_port'] = destination_port
        
        results = db.execute_query(query, params)
        return results[0] if results else None
    
    @staticmethod
    def get_customer_affinity(customer: str, plant_code: str) -> Optional[Dict[str, Any]]:
        """
        Get customer-plant historical relationship
        
        Args:
            customer: Customer identifier
            plant_code: Plant identifier
            
        Returns:
            Dictionary with affinity metrics or None
        """
        query = """
            SELECT 
                affinity_score,
                total_orders,
                success_rate,
                preferred_plant,
                avg_cost
            FROM customer_plant_affinity
            WHERE customer = %(customer)s
              AND plant_code = %(plant_code)s
        """
        
        results = db.execute_query(query, {
            'customer': customer,
            'plant_code': plant_code
        })
        
        return results[0] if results else None
    
    @staticmethod
    def update_order_plant_assignment(order_id: int, plant_code: str, origin_port: str,
                                     reasoning: str, confidence: float, 
                                     predicted_cost: float = None, predicted_tpt: float = None):
        """
        Update order with plant assignment
        
        Args:
            order_id: Order ID (numeric)
            plant_code: Selected plant code
            origin_port: Origin port for shipment
            reasoning: Text explanation of selection
            confidence: Confidence score (0-1)
            predicted_cost: Optional predicted freight cost
            predicted_tpt: Optional predicted transit time
        """
        query = """
            UPDATE orders
            SET 
                plant_code = %(plant_code)s,
                origin_port = %(origin_port)s,
                plant_selected_by = 'plant_coordinator_hybrid_agent',
                plant_selection_reason = %(reasoning)s,
                predicted_freight_cost = %(predicted_cost)s,
                predicted_tpt = %(predicted_tpt)s,
                status = 'approved',
                updated_at = NOW()
            WHERE order_id = %(order_id)s
        """
        
        db.execute_insert(query, {
            'order_id': order_id,
            'plant_code': plant_code,
            'origin_port': origin_port,
            'reasoning': reasoning,
            'predicted_cost': predicted_cost,
            'predicted_tpt': predicted_tpt
        })
        
        logger.info(f"✅ Updated order {order_id} with plant {plant_code}")
    
    @staticmethod
    def log_agent_decision(order_id: int, decision_value: str, reasoning: str, 
                          confidence: float, alternatives: List[Dict], 
                          processing_time_ms: int, method: str):
        """
        Log agent decision to audit trail
        
        Args:
            order_id: Order ID
            decision_value: Selected plant/carrier code
            reasoning: Text explanation
            confidence: Confidence score
            alternatives: List of alternative options considered
            processing_time_ms: Processing time in milliseconds
            method: Scoring method used (ml_primary, llm_override, etc.)
        """
        import json
        
        query = """
            INSERT INTO agent_decisions_log (
                order_id, agent_name, agent_version, decision_type, 
                decision_result, decision_value, reasoning_method, 
                reasoning_text, confidence, alternatives_considered, 
                processing_time_ms, timestamp
            ) VALUES (
                %(order_id)s, 'plant_coordinator_hybrid_agent', 'v3.0', 
                'plant_selection', 'APPROVED', %(decision_value)s, 
                %(method)s, %(reasoning)s, %(confidence)s, 
                %(alternatives)s::jsonb, %(processing_time_ms)s, NOW()
            )
        """
        
        db.execute_insert(query, {
            'order_id': order_id,
            'decision_value': decision_value,
            'method': method,
            'reasoning': reasoning,
            'confidence': confidence,
            'alternatives': json.dumps(alternatives),
            'processing_time_ms': processing_time_ms
        })
    
    @staticmethod
    def increment_plant_load(plant_code: str, weight: float):
        """
        Increment plant pending orders count
        
        Args:
            plant_code: Plant identifier
            weight: Order weight to add
        """
        query = """
            UPDATE plant_capacity
            SET 
                current_pending_orders = current_pending_orders + 1,
                current_total_weight = current_total_weight + %(weight)s,
                overall_utilization = (current_pending_orders + 1)::NUMERIC / NULLIF(max_daily_capacity, 0),
                capacity_status = CASE 
                    WHEN overall_utilization > 0.95 THEN 'OVERLOAD'
                    WHEN overall_utilization > 0.80 THEN 'HIGH'
                    WHEN overall_utilization > 0.60 THEN 'MODERATE'
                    ELSE 'AVAILABLE'
                END,
                last_updated = NOW()
            WHERE plant_code = %(plant_code)s
        """
        
        db.execute_insert(query, {'plant_code': plant_code, 'weight': weight})


# ============================================================================
# CARRIER SELECTION QUERIES
# ============================================================================

class CarrierQueries:
    """Database queries for carrier selection"""
    
    @staticmethod
    def get_candidate_rates(origin_port: str, dest_port: str, mode: str,
                            service_level: str, weight: float) -> List[Dict[str, Any]]:
        """
        Get all freight rates that match the shipment requirements,
        enriched with carrier performance data.
        Handles whitespace in database columns.
        
        Args:
            origin_port: Origin port code
            dest_port: Destination port code
            mode: Transportation mode (TRUCK, AIR, etc.)
            service_level: Service level (CRF, DTD, etc.)
            weight: Shipment weight
            
        Returns:
            List of rate dictionaries with carrier performance metrics
        """
        query = """
        SELECT 
            fr.rate_id,
            TRIM(fr.carrier) as carrier,
            TRIM(fr.orig_port_cd) as orig_port_cd,
            TRIM(fr.dest_port_cd) as dest_port_cd,
            TRIM(fr.mode_dsc) as mode_dsc,
            TRIM(fr.svc_cd) as svc_cd,
            fr.minm_wgh_qty,
            fr.max_wgh_qty,
            fr.minimum_cost,
            fr.rate,
            fr.tpt_day_cnt,
            cp.on_time_rate,
            cp.avg_tpt,
            cp.avg_freight_rate
        FROM freight_rates fr
        LEFT JOIN carrier_performance cp
          ON TRIM(fr.carrier) = TRIM(cp.carrier)
         AND TRIM(fr.mode_dsc) = TRIM(cp.mode)
         AND TRIM(fr.dest_port_cd) = TRIM(cp.destination_port)
         AND TRIM(fr.svc_cd) = TRIM(cp.service_level)
        WHERE TRIM(fr.orig_port_cd) = %(origin)s
          AND TRIM(fr.dest_port_cd) = %(dest)s
          AND TRIM(fr.mode_dsc) = %(mode)s
          AND TRIM(fr.svc_cd) = %(svc)s
          AND %(w)s BETWEEN fr.minm_wgh_qty AND fr.max_wgh_qty
        ORDER BY fr.rate ASC
        """
        
        results = db.execute_query(query, {
            "origin": origin_port.strip(),
            "dest": dest_port.strip(),
            "mode": mode.strip(),
            "svc": service_level.strip(),
            "w": weight,
        })
        
        logger.info(f"Found {len(results)} carrier rates for {origin_port}→{dest_port} ({mode}, {weight}kg)")
        return results
    
    @staticmethod
    def update_order_carrier_assignment(order_id: int, carrier: str, rate_id: int,
                                        predicted_cost: float, predicted_tpt: float,
                                        reasoning: str, confidence: float):
        """
        Update order with carrier assignment
        
        Args:
            order_id: Order ID (numeric)
            carrier: Selected carrier code
            rate_id: Selected rate ID from freight_rates
            predicted_cost: ML-predicted freight cost
            predicted_tpt: ML-predicted transit time
            reasoning: Text explanation of selection
            confidence: Confidence score (0-1)
        """
        query = """
        UPDATE orders
        SET 
            carrier = %(carrier)s,
            ml_assessment_date = NOW(),
            predicted_freight_cost = %(pred_cost)s,
            predicted_tpt = %(pred_tpt)s,
            plant_selection_reason = %(reasoning)s,
            risk_score = %(confidence)s,
            status = COALESCE(status, 'pending'),
            updated_at = NOW()
        WHERE order_id = %(order_id)s
        """
        
        db.execute_insert(query, {
            "carrier": carrier,
            "pred_cost": predicted_cost,
            "pred_tpt": predicted_tpt,
            "reasoning": reasoning,
            "confidence": confidence,
            "order_id": order_id,
        })
        
        logger.info(f"✅ Updated order {order_id} with carrier {carrier} (rate_id: {rate_id})")
    
    @staticmethod
    def log_carrier_decision(order_id: int, decision_value: str,
                             reasoning: str, confidence: float,
                             alternatives: list, processing_time_ms: int,
                             method: str):
        """
        Log carrier selection decision to audit trail
        
        Args:
            order_id: Order ID
            decision_value: Selected carrier code
            reasoning: Text explanation
            confidence: Confidence score
            alternatives: List of alternative carriers considered
            processing_time_ms: Processing time in milliseconds
            method: Scoring method used
        """
        import json
        
        query = """
        INSERT INTO agent_decisions_log (
            order_id, agent_name, agent_version, decision_type,
            decision_result, decision_value, reasoning_method,
            reasoning_text, confidence, alternatives_considered,
            processing_time_ms, timestamp
        ) VALUES (
            %(order_id)s, 'carrier_selection_agent', 'v1.0',
            'carrier_selection', 'APPROVED', %(decision_value)s,
            %(method)s, %(reasoning)s, %(confidence)s,
            %(alternatives)s::jsonb, %(processing_time_ms)s, NOW()
        )
        """
        
        db.execute_insert(query, {
            "order_id": order_id,
            "decision_value": decision_value,
            "method": method,
            "reasoning": reasoning,
            "confidence": confidence,
            "alternatives": json.dumps(alternatives),
            "processing_time_ms": processing_time_ms,
        })
        
        logger.info(f"✅ Logged carrier decision for order {order_id}: {decision_value}")
