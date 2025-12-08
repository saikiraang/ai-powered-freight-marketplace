"""
SQL queries for all agents: Plant Coordinator, Carrier Selection, Consolidation, and Routing
"""
from database.connection import db
import psycopg2
from psycopg2.extras import RealDictCursor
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


# ============================================================================
# CONSOLIDATION QUERIES
# ============================================================================


class ConsolidationQueries:
    """Database queries for consolidation agent"""
    
    @staticmethod
    def get_consolidation_candidates(
        time_window_hours: int = 24,
        customer: str = None,
        destination_port: str = None,
        service_level: str = None
    ) -> List[Dict[str, Any]]:
        """
        Find pending orders that could be consolidated
        
        Args:
            time_window_hours: Look for orders within this time window
            customer: Filter by customer (optional)
            destination_port: Filter by destination (optional)
            service_level: Filter by service level (optional)
            
        Returns:
            List of candidate orders
        """
        query = """
        SELECT 
            order_id,
            customer,
            plant_code,
            origin_port,
            destination_port,
            mode,
            service_level,
            weight,
            unit_quantity,
            total_freight_cost,
            order_date,
            product_priority,
            fragile,
            temperature_controlled
        FROM orders
        WHERE status = 'pending'
          AND consolidation_group_id IS NULL
          AND deleted_at IS NULL
          AND order_date >= NOW() - INTERVAL '%(window)s hours'
        """
        
        params = {'window': time_window_hours}
        
        if customer:
            query += " AND customer = %(customer)s"
            params['customer'] = customer
        
        if destination_port:
            query += " AND destination_port = %(dest)s"
            params['dest'] = destination_port
        
        if service_level:
            query += " AND service_level = %(svc)s"
            params['svc'] = service_level
        
        query += " ORDER BY customer, destination_port, service_level, order_date"
        
        results = db.execute_query(query, params)
        logger.info(f"Found {len(results)} consolidation candidates")
        return results
    
    @staticmethod
    def get_all_consolidation_opportunities() -> List[Dict[str, Any]]:
        """
        Get all unique customer/destination/service combinations
        that have multiple pending orders
        
        Returns:
            List of opportunities
        """
        query = """
        SELECT 
            customer,
            destination_port,
            service_level,
            COUNT(*) as order_count,
            SUM(weight) as total_weight,
            SUM(total_freight_cost) as total_cost
        FROM orders
        WHERE status = 'pending'
          AND consolidation_group_id IS NULL
          AND deleted_at IS NULL
          AND order_date >= NOW() - INTERVAL '24 hours'
        GROUP BY customer, destination_port, service_level
        HAVING COUNT(*) >= 2
        ORDER BY order_count DESC, total_cost DESC
        """
        
        results = db.execute_query(query, {})
        logger.info(f"Found {len(results)} consolidation opportunities")
        return results
    
    @staticmethod
    def get_bulk_freight_rate(
        origin_port: str,
        dest_port: str,
        mode: str,
        service_level: str,
        total_weight: float
    ) -> Optional[Dict[str, Any]]:
        """
        Get freight rate for consolidated shipment
        
        Returns rate that accommodates total weight
        """
        query = """
        SELECT 
            rate_id,
            carrier,
            rate,
            minimum_cost,
            minm_wgh_qty,
            max_wgh_qty
        FROM freight_rates
        WHERE TRIM(orig_port_cd) = %(origin)s
          AND TRIM(dest_port_cd) = %(dest)s
          AND TRIM(mode_dsc) = %(mode)s
          AND TRIM(svc_cd) = %(svc)s
          AND %(weight)s BETWEEN minm_wgh_qty AND max_wgh_qty
        ORDER BY rate ASC
        LIMIT 1
        """
        
        results = db.execute_query(query, {
            'origin': origin_port.strip(),
            'dest': dest_port.strip(),
            'mode': mode.strip(),
            'svc': service_level.strip(),
            'weight': total_weight
        })
        
        return results[0] if results else None
    
    @staticmethod
    def create_consolidation_group(
        group_id: str,
        customer: str,
        destination_port: str,
        service_level: str,
        mode: str,
        total_orders: int,
        total_weight: float,
        standalone_cost: float,
        consolidated_cost: float,
        savings: float,
        savings_percentage: float,
        decision_method: str,
        decision_reasoning: str,
        llm_confidence: float
    ):
        """Create a new consolidation group"""
        query = """
        INSERT INTO consolidation_groups (
            consolidation_group_id,
            customer,
            destination_port,
            service_level,
            mode,
            total_orders,
            total_weight,
            standalone_cost,
            consolidated_cost,
            savings,
            savings_percentage,
            decision_method,
            decision_reasoning,
            llm_confidence,
            status,
            created_at
        ) VALUES (
            %(group_id)s, %(customer)s, %(dest)s, %(svc)s, %(mode)s,
            %(total_orders)s, %(total_weight)s, %(standalone_cost)s,
            %(consolidated_cost)s, %(savings)s, %(savings_pct)s,
            %(method)s, %(reasoning)s, %(confidence)s,
            'pending', NOW()
        )
        """
        
        db.execute_insert(query, {
            'group_id': group_id,
            'customer': customer,
            'dest': destination_port,
            'svc': service_level,
            'mode': mode,
            'total_orders': total_orders,
            'total_weight': total_weight,
            'standalone_cost': standalone_cost,
            'consolidated_cost': consolidated_cost,
            'savings': savings,
            'savings_pct': savings_percentage,
            'method': decision_method,
            'reasoning': decision_reasoning,
            'confidence': llm_confidence
        })
        
        logger.info(f"✅ Created consolidation group: {group_id}")
    
    @staticmethod
    def assign_orders_to_group(order_ids: List[str], group_id: str):
        """Assign orders to consolidation group"""
        query = """
        UPDATE orders
        SET 
            consolidation_group_id = %(group_id)s,
            consolidation_decision = 'CONSOLIDATED',
            updated_at = NOW()
        WHERE order_id = ANY(%(order_ids)s)
        """
        
        db.execute_insert(query, {
            'group_id': group_id,
            'order_ids': order_ids
        })
        
        logger.info(f"✅ Assigned {len(order_ids)} orders to group {group_id}")
    
    @staticmethod
    def log_consolidation_decision(
        group_id: str,
        order_ids: List[str],
        decision: str,
        reasoning: str,
        confidence: float,
        savings: float,
        processing_time_ms: int
    ):
        """Log consolidation decision to audit trail"""
        import json
        
        for order_id in order_ids:
            query = """
            INSERT INTO agent_decisions_log (
                order_id, agent_name, agent_version, decision_type,
                decision_result, decision_value, reasoning_method,
                reasoning_text, confidence, alternatives_considered,
                processing_time_ms, timestamp
            ) VALUES (
                %(order_id)s, 'consolidation_agent', 'v1.0',
                'consolidation', %(decision)s, %(group_id)s,
                'ml_and_llm_hybrid', %(reasoning)s, %(confidence)s,
                %(alternatives)s::jsonb, %(time_ms)s, NOW()
            )
            """
            
            db.execute_insert(query, {
                'order_id': order_id,
                'decision': decision,
                'group_id': group_id,
                'reasoning': reasoning,
                'confidence': confidence,
                'alternatives': json.dumps({'savings': savings}),
                'time_ms': processing_time_ms
            })


# ============================================================================
# ROUTING QUERIES (Updated for your schema)
# ============================================================================


class RoutingQueries:
    """Database query methods for routing operations."""
    
    def __init__(self):
        self.conn_params = {
            'dbname': 'supply_chain',
            'user': 'supply_chain_user',
            'password': '123231',
            'host': 'localhost',
            'port': 5432
        }
    
    def _get_connection(self):
        """Create database connection."""
        return psycopg2.connect(**self.conn_params)
    
    def find_routes(
        self,
        origin_port: str,
        destination_port: str,
        mode: str = "SEA",
        max_hops: int = 2,
        max_cost: Optional[float] = None,
        max_transit_time: Optional[int] = None,
        exclude_ports: List[str] = None,
        exclude_carriers: List[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Find all viable routes using graph-based pathfinding.
        
        Returns list of route dictionaries with segments and costs.
        """
        from agents.routing.graph_builder import RoutingGraphBuilder

        exclude_ports = set(exclude_ports or [])
        exclude_carriers = set(exclude_carriers or [])
        
        try:
            with self._get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Get all freight lanes for the mode
                    # Using default reliability score since carriers table doesn't have it
                    cur.execute("""
                        SELECT 
                            TRIM(fr.orig_port_cd) AS origin_port,
                            TRIM(fr.dest_port_cd) AS destination_port,
                            TRIM(fr.carrier) AS carrier,
                            fr.rate AS rate_per_kg,
                            fr.tpt_day_cnt AS transit_time_days,
                            0.75 AS reliability_score,
                            TRIM(fr.mode_dsc) AS mode
                        FROM freight_rates fr
                        WHERE TRIM(fr.mode_dsc) = %s
                    """, (mode.strip(),))
                    
                    lanes = [dict(row) for row in cur.fetchall()]
            
            if not lanes:
                logger.warning(f"No freight lanes found for mode {mode}")
                return []
            
            # Build routing graph
            graph_builder = RoutingGraphBuilder(lanes)
            
            # Find all possible route paths
            route_paths = graph_builder.find_routes(
                origin=origin_port,
                destination=destination_port,
                max_hops=max_hops,
                exclude_ports=exclude_ports,
                exclude_carriers=exclude_carriers
            )
            
            if not route_paths:
                logger.info(f"No routes found from {origin_port} to {destination_port}")
                return []
            
            # Build detailed route information
            detailed_routes = graph_builder.get_all_route_details(
                routes=route_paths,
                weight_kg=1000,  # Use standard weight for comparison
                exclude_carriers=exclude_carriers
            )
            
            # Apply cost and time filters
            filtered_routes = []
            for route in detailed_routes:
                if max_cost and route['total_cost'] > max_cost:
                    continue
                if max_transit_time and route['total_transit_time'] > max_transit_time:
                    continue
                filtered_routes.append(route)
            
            logger.info(f"Found {len(filtered_routes)} viable routes")
            return filtered_routes
            
        except Exception as e:
            logger.error(f"Error finding routes: {e}")
            raise

    def find_routes(
        self,
        origin_port: str,
        destination_port: str,
        mode: str = "SEA",
        max_hops: int = 2,
        max_cost: Optional[float] = None,
        max_transit_time: Optional[int] = None,
        exclude_ports: List[str] = None,
        exclude_carriers: List[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Find all viable routes using graph-based pathfinding.
    
        Returns list of route dictionaries with segments and costs.
        """
        # Import here to avoid circular import
        from agents.routing.graph_builder import RoutingGraphBuilder
    
        exclude_ports = set(exclude_ports or [])
        exclude_carriers = set(exclude_carriers or [])
    
        try:
            with self._get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Get all freight lanes for the mode
                    cur.execute("""
                        SELECT 
                            TRIM(fr.orig_port_cd) AS origin_port,
                            TRIM(fr.dest_port_cd) AS destination_port,
                            TRIM(fr.carrier) AS carrier,
                            fr.rate AS rate_per_kg,
                            fr.tpt_day_cnt AS transit_time_days,
                            0.75 AS reliability_score,
                            TRIM(fr.mode_dsc) AS mode
                        FROM freight_rates fr
                        WHERE TRIM(fr.mode_dsc) = %s
                    """, (mode.strip(),))
                
                    lanes = [dict(row) for row in cur.fetchall()]
        
            if not lanes:
                logger.warning(f"No freight lanes found for mode {mode}")
                return []
        
            # Build routing graph
            graph_builder = RoutingGraphBuilder(lanes)
        
            # Find all possible route paths
            route_paths = graph_builder.find_routes(
                origin=origin_port,
                destination=destination_port,
                max_hops=max_hops,
                exclude_ports=exclude_ports,
                exclude_carriers=exclude_carriers
            )
        
            if not route_paths:
                logger.info(f"No routes found from {origin_port} to {destination_port}")
                return []
        
            # Build detailed route information
            detailed_routes = graph_builder.get_all_route_details(
                routes=route_paths,
                weight_kg=1000,  # Use standard weight for comparison
                exclude_carriers=exclude_carriers
            )
        
            # Apply cost and time filters
            filtered_routes = []
            for route in detailed_routes:
                if max_cost and route['total_cost'] > max_cost:
                    continue
                if max_transit_time and route['total_transit_time'] > max_transit_time:
                    continue
                filtered_routes.append(route)
        
            logger.info(f"Found {len(filtered_routes)} viable routes")
            return filtered_routes
        
        except Exception as e:
            logger.error(f"Error finding routes: {e}")
            raise

    def get_port_connections(self, port_code: str, mode: str = "SEA") -> List[Dict[str, Any]]:
        """Get all ports directly connected to given port."""
        try:
            with self._get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT DISTINCT
                            TRIM(fr.dest_port_cd) AS destination_port,
                            p.port_name,
                            COUNT(DISTINCT TRIM(fr.carrier)) as carrier_count,
                            MIN(fr.rate) as min_rate,
                            MIN(fr.tpt_day_cnt) as min_transit_time
                        FROM freight_rates fr
                        JOIN ports p ON TRIM(fr.dest_port_cd) = p.port_code
                        WHERE TRIM(fr.orig_port_cd) = %s
                          AND TRIM(fr.mode_dsc) = %s
                        GROUP BY TRIM(fr.dest_port_cd), p.port_name
                        ORDER BY min_rate
                    """, (port_code.strip(), mode.strip()))
                    
                    return [dict(row) for row in cur.fetchall()]
        except Exception as e:
            logger.error(f"Error getting port connections: {e}")
            raise
    
    def get_lane_rates(
        self,
        origin_port: str,
        destination_port: str,
        mode: str = "SEA"
    ) -> List[Dict[str, Any]]:
        """Get all carrier rates for a specific lane."""
        try:
            with self._get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Using default values for reliability_score and on_time_delivery_pct
                    # since carriers table doesn't have these columns
                    cur.execute("""
                        SELECT 
                            TRIM(fr.carrier) AS carrier,
                            c.carrier_name,
                            fr.rate AS rate_per_kg,
                            fr.tpt_day_cnt AS transit_time_days,
                            0.75 AS reliability_score,
                            0.85 AS on_time_delivery_pct
                        FROM freight_rates fr
                        JOIN carriers c ON TRIM(fr.carrier) = TRIM(c.carrier_code)
                        WHERE TRIM(fr.orig_port_cd) = %s
                          AND TRIM(fr.dest_port_cd) = %s
                          AND TRIM(fr.mode_dsc) = %s
                        ORDER BY fr.rate
                    """, (origin_port.strip(), destination_port.strip(), mode.strip()))
                    
                    return [dict(row) for row in cur.fetchall()]
        except Exception as e:
            logger.error(f"Error getting lane rates: {e}")
            raise
    
    def validate_route(
        self,
        route_segments: List[Dict[str, Any]],
        weight_kg: float,
        required_delivery_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """Validate route feasibility and return detailed analysis."""
        warnings = []
        issues = []
        total_cost = 0
        total_transit_time = 0
        
        try:
            with self._get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    for i, segment in enumerate(route_segments):
                        # Validate carrier exists
                        cur.execute("""
                            SELECT carrier_name
                            FROM carriers
                            WHERE TRIM(carrier_code) = %s
                        """, (segment['carrier'].strip(),))
                        
                        carrier = cur.fetchone()
                        if not carrier:
                            issues.append(f"Segment {i+1}: Carrier {segment['carrier']} not found")
                            continue
                        
                        # Get current rate using your actual column names
                        cur.execute("""
                            SELECT rate AS rate_per_kg, tpt_day_cnt AS transit_time_days
                            FROM freight_rates
                            WHERE TRIM(orig_port_cd) = %s
                              AND TRIM(dest_port_cd) = %s
                              AND TRIM(carrier) = %s
                              AND TRIM(mode_dsc) = %s
                        """, (
                            segment['origin_port'].strip(),
                            segment['destination_port'].strip(),
                            segment['carrier'].strip(),
                            segment.get('mode', 'SEA').strip()
                        ))
                        
                        rate = cur.fetchone()
                        if not rate:
                            issues.append(
                                f"Segment {i+1}: No valid rate found for "
                                f"{segment['origin_port']} to {segment['destination_port']}"
                            )
                        else:
                            total_cost += rate['rate_per_kg'] * weight_kg
                            total_transit_time += rate['transit_time_days']
            
            is_feasible = len(issues) == 0
            
            return {
                'is_feasible': is_feasible,
                'total_cost': round(total_cost, 2),
                'total_transit_time': total_transit_time,
                'warnings': warnings,
                'issues': issues
            }
            
        except Exception as e:
            logger.error(f"Error validating route: {e}")
            return {
                'is_feasible': False,
                'error': str(e),
                'warnings': [],
                'issues': [f"Validation error: {str(e)}"]
            }
    
    def save_route(self, route_data: Dict[str, Any]) -> int:
        """Save a route to the database and return route_id."""
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cur:
                    # Insert route header
                    cur.execute("""
                        INSERT INTO routes (
                            origin_port, destination_port, mode,
                            total_cost, total_transit_time, hops,
                            reliability_score, created_at
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                        RETURNING route_id
                    """, (
                        route_data['route_path'][0],
                        route_data['route_path'][-1],
                        route_data.get('mode', 'SEA'),
                        route_data['total_cost'],
                        route_data['total_transit_time'],
                        route_data['hops'],
                        route_data['reliability_score']
                    ))
                    
                    route_id = cur.fetchone()[0]
                    
                    # Insert route segments
                    for segment in route_data['segments']:
                        cur.execute("""
                            INSERT INTO route_segments (
                                route_id, segment_number, origin_port,
                                destination_port, carrier, segment_cost,
                                transit_time_days
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """, (
                            route_id,
                            segment['segment_number'],
                            segment['origin_port'],
                            segment['destination_port'],
                            segment['carrier'],
                            segment['segment_cost'],
                            segment['transit_time_days']
                        ))
                    
                    conn.commit()
                    logger.info(f"Saved route {route_id}")
                    return route_id
                    
        except Exception as e:
            logger.error(f"Error saving route: {e}")
            raise

# ============================================================================
# SELF-HEALING QUERIES
# ============================================================================
# ============================================================================
# SELF-HEALING QUERIES
# ============================================================================



class SelfHealingQueries:
    """Database queries for self-healing agent"""
    
    @staticmethod
    def get_order_details(order_id: str) -> Optional[Dict[str, Any]]:
        """Get complete order details for healing"""
        if not order_id:
            return None
            
        query = """
            SELECT 
                order_id,
                customer,
                plant_code,
                origin_port,
                destination_port,
                carrier,
                mode,
                service_level,
                weight,
                tpt,
                total_freight_cost,
                total_landed_cost,
                promised_delivery_date,
                predicted_tpt,
                status,
                product_priority,
                fragile,
                temperature_controlled,
                order_date,
                created_at
            FROM orders
            WHERE order_id = %(order_id)s
              AND deleted_at IS NULL
        """
        
        results = db.execute_query(query, {'order_id': order_id})
        return results[0] if results else None
    
    @staticmethod
    def get_active_shipments() -> List[Dict[str, Any]]:
        """Get all active shipments for monitoring"""
        query = """
            SELECT 
                order_id,
                customer,
                plant_code,
                origin_port,
                destination_port,
                carrier,
                mode,
                weight,
                status,
                promised_delivery_date,
                predicted_tpt,
                order_date
            FROM orders
            WHERE status IN ('approved', 'in_transit', 'processing')
              AND deleted_at IS NULL
            ORDER BY promised_delivery_date ASC NULLS LAST
        """
        
        return db.execute_query(query, {})
    
    @staticmethod
    def get_at_risk_orders() -> List[Dict[str, Any]]:
        """Get orders at risk of disruption"""
        query = """
            SELECT 
                o.order_id,
                o.customer,
                o.plant_code,
                o.origin_port,
                o.destination_port,
                o.carrier,
                o.mode,
                o.weight,
                o.promised_delivery_date,
                o.predicted_tpt,
                o.risk_score
            FROM orders o
            WHERE o.status IN ('approved', 'in_transit')
              AND o.deleted_at IS NULL
              AND (
                  o.risk_score > 0.7
                  OR o.promised_delivery_date < (CURRENT_DATE + INTERVAL '3 days')
                  OR o.predicted_delay_probability > 0.5
              )
            ORDER BY o.risk_score DESC NULLS LAST
        """
        
        return db.execute_query(query, {})
    
    @staticmethod
    def get_all_pending_orders() -> List[Dict[str, Any]]:
        """Get all pending orders"""
        query = """
            SELECT order_id, customer, plant_code, origin_port, 
                   destination_port, carrier, mode, weight, status
            FROM orders
            WHERE status = 'pending'
              AND deleted_at IS NULL
            LIMIT 1000
        """
        
        return db.execute_query(query, {})
    
    @staticmethod
    def get_carrier_recent_performance(carrier: str, days: int = 7) -> Optional[Dict[str, Any]]:
        """Get recent carrier performance metrics"""
        if not carrier or (isinstance(carrier, str) and not carrier.strip()):
            return None
        
        query = """
            SELECT 
                carrier,
                on_time_rate,
                avg_tpt,
                avg_freight_rate,
                total_orders,
                GREATEST(0, avg_tpt - %(expected_tpt)s) as avg_delay_days
            FROM carrier_performance
            WHERE TRIM(carrier) = %(carrier)s
              AND mode IS NOT NULL
            LIMIT 1
        """
        
        try:
            results = db.execute_query(query, {
                'carrier': carrier.strip(),
                'expected_tpt': 7  # Default expected transit time
            })
            
            return results[0] if results else None
        except Exception as e:
            logger.error(f"Error fetching carrier performance for {carrier}: {e}")
            return None
    
    @staticmethod
    def get_port_congestion_level(port_code: str) -> Optional[Dict[str, Any]]:
        """Get port congestion information"""
        if not port_code or (isinstance(port_code, str) and not port_code.strip()):
            return None
            
        # This would typically come from an external API or port_status table
        # For now, return simulated data based on port capacity
        query = """
            SELECT 
                %(port)s as port_code,
                CASE 
                    WHEN COUNT(*) > 100 THEN 'HIGH'
                    WHEN COUNT(*) > 50 THEN 'MEDIUM'
                    ELSE 'LOW'
                END as congestion_level,
                CASE 
                    WHEN COUNT(*) > 100 THEN 3
                    WHEN COUNT(*) > 50 THEN 1
                    ELSE 0
                END as expected_delay_days,
                COUNT(*) as waiting_vessels
            FROM orders
            WHERE (origin_port = %(port)s OR destination_port = %(port)s)
              AND status IN ('approved', 'in_transit')
              AND deleted_at IS NULL
            GROUP BY origin_port, destination_port
        """
        
        try:
            results = db.execute_query(query, {'port': port_code.strip()})
            return results[0] if results else None
        except Exception as e:
            logger.error(f"Error fetching port congestion for {port_code}: {e}")
            return None
    
    @staticmethod
    def get_plant_capacity_status(plant_code: str) -> Optional[Dict[str, Any]]:
        """Get plant capacity status"""
        if not plant_code or (isinstance(plant_code, str) and not plant_code.strip()):
            return None
            
        query = """
            SELECT 
                plant_code,
                max_daily_capacity,
                current_pending_orders,
                overall_utilization,
                capacity_status
            FROM plant_capacity
            WHERE plant_code = %(plant_code)s
        """
        
        try:
            results = db.execute_query(query, {'plant_code': plant_code.strip()})
            return results[0] if results else None
        except Exception as e:
            logger.error(f"Error fetching plant capacity for {plant_code}: {e}")
            return None
    
    @staticmethod
    def get_route_status(origin: str, destination: str, mode: str) -> Optional[Dict[str, Any]]:
        """Get route status (disruptions, weather, etc.)"""
        # Validate all inputs are non-empty
        if not all([origin, destination, mode]):
            return {'status': 'UNKNOWN'}
        
        if any(isinstance(val, str) and not val.strip() for val in [origin, destination, mode]):
            return {'status': 'UNKNOWN'}
        
        # This would integrate with external APIs
        # For now, check if route exists and is active
        query = """
            SELECT 
                TRIM(orig_port_cd) as origin_port,
                TRIM(dest_port_cd) as destination_port,
                TRIM(mode_dsc) as mode,
                COUNT(DISTINCT carrier) as carrier_count,
                CASE 
                    WHEN COUNT(DISTINCT carrier) = 0 THEN 'DISRUPTED'
                    WHEN COUNT(DISTINCT carrier) < 2 THEN 'LIMITED'
                    ELSE 'NORMAL'
                END as status
            FROM freight_rates
            WHERE TRIM(orig_port_cd) = %(origin)s
              AND TRIM(dest_port_cd) = %(destination)s
              AND TRIM(mode_dsc) = %(mode)s
            GROUP BY TRIM(orig_port_cd), TRIM(dest_port_cd), TRIM(mode_dsc)
        """
        
        try:
            results = db.execute_query(query, {
                'origin': origin.strip(),
                'destination': destination.strip(),
                'mode': mode.strip()
            })
            
            return results[0] if results else {'status': 'DISRUPTED'}
        except Exception as e:
            logger.error(f"Error fetching route status for {origin}->{destination}: {e}")
            return {'status': 'DISRUPTED'}
    
    @staticmethod
    def update_order_carrier(order_id: str, new_carrier: str, reason: str):
        """Update order with new carrier"""
        if not all([order_id, new_carrier]):
            logger.error("Cannot update carrier: missing order_id or new_carrier")
            return
            
        query = """
            UPDATE orders
            SET 
                carrier = %(new_carrier)s,
                plant_selection_reason = %(reason)s,
                updated_at = NOW()
            WHERE order_id = %(order_id)s
        """
        
        try:
            db.execute_insert(query, {
                'order_id': order_id,
                'new_carrier': new_carrier,
                'reason': reason or 'Carrier updated by self-healing agent'
            })
        except Exception as e:
            logger.error(f"Error updating carrier for order {order_id}: {e}")
    
    @staticmethod
    def update_order_route(
        order_id: str,
        new_route_path: List[str],
        new_carriers: List[str],
        new_mode: str = None,
        reason: str = None
    ):
        """Update order with new route"""
        if not order_id or not new_route_path:
            logger.error("Cannot update route: missing order_id or route_path")
            return
            
        query = """
            UPDATE orders
            SET 
                origin_port = %(new_origin)s,
                destination_port = %(new_destination)s,
                carrier = %(primary_carrier)s,
                mode = COALESCE(%(new_mode)s, mode),
                plant_selection_reason = %(reason)s,
                routing_optimization_applied = TRUE,
                updated_at = NOW()
            WHERE order_id = %(order_id)s
        """
        
        try:
            db.execute_insert(query, {
                'order_id': order_id,
                'new_origin': new_route_path[0] if new_route_path else None,
                'new_destination': new_route_path[-1] if new_route_path else None,
                'primary_carrier': new_carriers[0] if new_carriers else None,
                'new_mode': new_mode,
                'reason': reason or 'Route optimized by self-healing agent'
            })
        except Exception as e:
            logger.error(f"Error updating route for order {order_id}: {e}")
    
    @staticmethod
    def update_order_plant(
        order_id: str,
        new_plant: str,
        new_origin_port: str,
        reason: str
    ):
        """Update order with new plant"""
        if not all([order_id, new_plant, new_origin_port]):
            logger.error("Cannot update plant: missing required fields")
            return
            
        query = """
            UPDATE orders
            SET 
                plant_code = %(new_plant)s,
                origin_port = %(new_origin_port)s,
                plant_selected_by = 'self_healing_agent',
                plant_selection_reason = %(reason)s,
                updated_at = NOW()
            WHERE order_id = %(order_id)s
        """
        
        try:
            db.execute_insert(query, {
                'order_id': order_id,
                'new_plant': new_plant,
                'new_origin_port': new_origin_port,
                'reason': reason or 'Plant reassigned by self-healing agent'
            })
        except Exception as e:
            logger.error(f"Error updating plant for order {order_id}: {e}")
    
    @staticmethod
    def log_healing_action(
        order_id: str,
        disruption_type: str,
        recovery_action: str,
        recovery_details: Dict[str, Any],
        healing_status: str
    ):
        """Log self-healing action to database"""
        if not all([order_id, disruption_type, recovery_action]):
            logger.error("Cannot log healing action: missing required fields")
            return
            
        query = """
            INSERT INTO healing_actions (
                order_id,
                disruption_type,
                severity,
                recovery_action,
                recovery_details,
                healing_status,
                detected_at,
                resolved_at,
                created_at
            ) VALUES (
                %(order_id)s,
                %(disruption_type)s,
                %(severity)s,
                %(recovery_action)s,
                %(recovery_details)s::jsonb,
                %(healing_status)s,
                NOW(),
                NOW(),
                NOW()
            )
        """
        
        try:
            db.execute_insert(query, {
                'order_id': order_id,
                'disruption_type': disruption_type,
                'severity': recovery_details.get('severity', 'MEDIUM') if recovery_details else 'MEDIUM',
                'recovery_action': recovery_action,
                'recovery_details': json.dumps(recovery_details or {}),
                'healing_status': healing_status
            })
        except Exception as e:
            logger.error(f"Error logging healing action for order {order_id}: {e}")
    
    @staticmethod
    def create_notification(
        order_id: str,
        notification_type: str,
        message: str,
        details: Dict[str, Any] = None,
        severity: str = 'INFO'
    ):
        """Create notification for stakeholders"""
        if not all([order_id, notification_type, message]):
            logger.error("Cannot create notification: missing required fields")
            return
            
        query = """
            INSERT INTO notifications (
                order_id,
                notification_type,
                message,
                details,
                severity,
                created_at,
                is_read
            ) VALUES (
                %(order_id)s,
                %(notification_type)s,
                %(message)s,
                %(details)s::jsonb,
                %(severity)s,
                NOW(),
                FALSE
            )
        """
        
        try:
            db.execute_insert(query, {
                'order_id': order_id,
                'notification_type': notification_type,
                'message': message,
                'details': json.dumps(details or {}),
                'severity': severity
            })
        except Exception as e:
            logger.error(f"Error creating notification for order {order_id}: {e}")
    
    @staticmethod
    def get_healing_history(
        order_id: str = None,
        days: int = 7
    ) -> List[Dict[str, Any]]:
        """Get history of healing actions"""
        query = """
            SELECT 
                healing_id,
                order_id,
                disruption_type,
                severity,
                recovery_action,
                recovery_details,
                healing_status,
                detected_at,
                resolved_at
            FROM healing_actions
            WHERE detected_at >= NOW() - INTERVAL '%(days)s days'
        """
        
        if order_id:
            query += " AND order_id = %(order_id)s"
        
        query += " ORDER BY detected_at DESC LIMIT 100"
        
        try:
            return db.execute_query(query, {'order_id': order_id, 'days': days})
        except Exception as e:
            logger.error(f"Error fetching healing history: {e}")
            return []
    
    @staticmethod
    def get_disruption_analytics(days: int = 30) -> Dict[str, Any]:
        """Get analytics on disruptions and healing effectiveness"""
        query = """
            SELECT 
                disruption_type,
                COUNT(*) as total_disruptions,
                SUM(CASE WHEN healing_status = 'SUCCESS' THEN 1 ELSE 0 END) as successful_healings,
                AVG(EXTRACT(EPOCH FROM (resolved_at - detected_at))/3600) as avg_resolution_hours,
                MAX(severity) as max_severity
            FROM healing_actions
            WHERE detected_at >= NOW() - INTERVAL '%(days)s days'
            GROUP BY disruption_type
        """
        
        try:
            results = db.execute_query(query, {'days': days})
            
            total_disruptions = sum(r['total_disruptions'] for r in results) if results else 0
            successful_healings = sum(r['successful_healings'] for r in results) if results else 0
            
            return {
                'period_days': days,
                'disruptions_by_type': results,
                'total_disruptions': total_disruptions,
                'overall_success_rate': (
                    successful_healings / total_disruptions
                    if total_disruptions > 0 else 0
                )
            }
        except Exception as e:
            logger.error(f"Error fetching disruption analytics: {e}")
            return {
                'period_days': days,
                'disruptions_by_type': [],
                'total_disruptions': 0,
                'overall_success_rate': 0
            }
