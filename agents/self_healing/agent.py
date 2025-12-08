"""
Self-Healing Agent - Autonomous disruption detection and recovery
Monitors shipments and coordinates with other agents to resolve issues
"""
from typing import Dict, Any, List, Optional
from typing_extensions import TypedDict
from datetime import datetime, timedelta
import logging

from agents.plant_coordinator.agent import PlantCoordinatorHybridAgent
from agents.routing.agent import RoutingAgent
from agents.carrier_selection.agent import CarrierSelectionAgent
from agents.consolidation.agent import ConsolidationAgent
from database.queries import SelfHealingQueries
from .disruption_detector import DisruptionDetector
from .recovery_strategies import RecoveryStrategyEngine
from .tools import (
    detect_shipment_disruptions,
    assess_recovery_options,
    execute_recovery_action,
    notify_stakeholders
)

logger = logging.getLogger(__name__)


class HealingState(TypedDict):
    """State for self-healing workflow"""
    order_id: str
    disruption_type: str
    severity: str
    detected_at: datetime
    root_cause: Optional[str]
    recovery_options: List[Dict[str, Any]]
    selected_recovery: Optional[Dict[str, Any]]
    healing_status: str
    messages: List[str]
    errors: List[str]


class SelfHealingAgent:
    """
    Self-Healing Agent that detects and recovers from supply chain disruptions
    
    Capabilities:
    - Detect carrier delays, port congestion, capacity issues
    - Coordinate with Plant, Routing, Carrier, Consolidation agents
    - Execute automated recovery actions
    - Learn from past disruptions
    """
    
    def __init__(self):
        """Initialize self-healing agent and connect to other agents."""
        # Connect to other agents
        self.plant_agent = PlantCoordinatorHybridAgent()
        self.routing_agent = RoutingAgent()
        self.carrier_agent = CarrierSelectionAgent()
        self.consolidation_agent = ConsolidationAgent()
        
        # Self-healing components
        self.queries = SelfHealingQueries()
        self.detector = DisruptionDetector()
        self.recovery_engine = RecoveryStrategyEngine()
        
        logger.info("Self-Healing Agent initialized with 4 agent connections")
    
    def monitor_and_heal(
        self,
        order_id: str = None,
        scan_mode: str = "active_orders"
    ) -> Dict[str, Any]:
        """
        Main entry point: Monitor shipments and auto-heal disruptions
        
        Args:
            order_id: Specific order to check (optional)
            scan_mode: 'active_orders', 'at_risk', 'all'
        
        Returns:
            Summary of healing actions taken
        """
        try:
            logger.info(f"Starting self-healing scan: {scan_mode}")
            
            # Step 1: Detect disruptions
            if order_id:
                disruptions = [self.detector.check_order(order_id)]
            else:
                disruptions = self.detector.scan_active_shipments(scan_mode)
            
            if not disruptions:
                logger.info("No disruptions detected")
                return {
                    "success": True,
                    "disruptions_found": 0,
                    "healings_performed": 0,
                    "message": "All shipments healthy"
                }
            
            # Step 2: Heal each disruption
            healing_results = []
            for disruption in disruptions:
                if disruption['severity'] in ['HIGH', 'CRITICAL']:
                    result = self.heal_disruption(disruption)
                    healing_results.append(result)
            
            # Step 3: Return summary
            successful_healings = sum(1 for r in healing_results if r['success'])
            
            return {
                "success": True,
                "disruptions_found": len(disruptions),
                "healings_performed": successful_healings,
                "results": healing_results,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Self-healing failed: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "disruptions_found": 0,
                "healings_performed": 0
            }
    
    def heal_disruption(self, disruption: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute healing workflow for a single disruption
        
        Args:
            disruption: Disruption details (type, severity, order_id, etc.)
        
        Returns:
            Healing result with actions taken
        """
        try:
            order_id = disruption['order_id']
            disruption_type = disruption['type']
            
            logger.info(
                f"Healing order {order_id}: {disruption_type} "
                f"(severity: {disruption['severity']})"
            )
            
            # Get order details
            order = self.queries.get_order_details(order_id)
            if not order:
                return {
                    "success": False,
                    "order_id": order_id,
                    "error": "Order not found"
                }
            
            # Determine recovery strategy
            recovery_strategy = self.recovery_engine.select_strategy(
                disruption_type=disruption_type,
                severity=disruption['severity'],
                order=order
            )
            
            # Execute recovery based on disruption type
            if disruption_type == 'CARRIER_DELAY':
                result = self._heal_carrier_delay(order, disruption, recovery_strategy)
            
            elif disruption_type == 'PORT_CONGESTION':
                result = self._heal_port_congestion(order, disruption, recovery_strategy)
            
            elif disruption_type == 'PLANT_CAPACITY_ISSUE':
                result = self._heal_plant_capacity(order, disruption, recovery_strategy)
            
            elif disruption_type == 'ROUTE_DISRUPTION':
                result = self._heal_route_disruption(order, disruption, recovery_strategy)
            
            else:
                result = {
                    "success": False,
                    "error": f"Unknown disruption type: {disruption_type}"
                }
            
            # Log healing action
            if result['success']:
                self.queries.log_healing_action(
                    order_id=order_id,
                    disruption_type=disruption_type,
                    recovery_action=result['action_taken'],
                    recovery_details=result,
                    healing_status='SUCCESS'
                )
            
            return result
            
        except Exception as e:
            logger.error(f"Healing failed for order {order_id}: {e}", exc_info=True)
            return {
                "success": False,
                "order_id": order_id,
                "error": str(e)
            }
    
    def _heal_carrier_delay(
        self,
        order: Dict[str, Any],
        disruption: Dict[str, Any],
        strategy: str
    ) -> Dict[str, Any]:
        """
        Heal carrier delay by finding alternate carrier
        Uses Carrier Selection Agent
        """
        logger.info(f"Healing carrier delay for order {order['order_id']}")
        
        try:
            # Get alternate carriers from Carrier Selection Agent
            alternate_result = self.carrier_agent.select_carriers(
                route_segments=[{
                    'origin_port': order['origin_port'],
                    'destination_port': order['destination_port']
                }],
                weight_kg=float(order['weight']),
                mode=order['mode'],
                exclude_carriers=[order['carrier']]  # Exclude current delayed carrier
            )
            
            if not alternate_result.get('carriers'):
                return {
                    "success": False,
                    "order_id": order['order_id'],
                    "error": "No alternate carriers available"
                }
            
            # Select best alternate carrier
            new_carrier = alternate_result['carriers'][0]
            
            # Update order with new carrier
            self.queries.update_order_carrier(
                order_id=order['order_id'],
                new_carrier=new_carrier,
                reason=f"Auto-healing: Original carrier delayed. Switched from {order['carrier']} to {new_carrier}"
            )
            
            # Notify stakeholders
            self._notify_recovery(
                order_id=order['order_id'],
                action="Carrier switched",
                details=f"{order['carrier']} → {new_carrier}"
            )
            
            return {
                "success": True,
                "order_id": order['order_id'],
                "action_taken": "CARRIER_REPLACEMENT",
                "old_carrier": order['carrier'],
                "new_carrier": new_carrier,
                "estimated_recovery_time": "2-4 hours"
            }
            
        except Exception as e:
            logger.error(f"Carrier healing failed: {e}")
            return {
                "success": False,
                "order_id": order['order_id'],
                "error": str(e)
            }
    
    def _heal_port_congestion(
        self,
        order: Dict[str, Any],
        disruption: Dict[str, Any],
        strategy: str
    ) -> Dict[str, Any]:
        """
        Heal port congestion by finding alternate route
        Uses Routing Agent
        """
        logger.info(f"Healing port congestion for order {order['order_id']}")
        
        try:
            congested_port = disruption.get('affected_port')
            
            # Find alternate route avoiding congested port
            alternate_route = self.routing_agent.find_optimal_route(
                origin_port=order['origin_port'],
                destination_port=order['destination_port'],
                mode=order['mode'],
                weight_kg=float(order['weight']),
                priority_mode='speed',  # Prioritize speed to recover delay
                exclude_ports=[congested_port] if congested_port else []
            )
            
            if not alternate_route['success']:
                return {
                    "success": False,
                    "order_id": order['order_id'],
                    "error": "No alternate route available"
                }
            
            new_route = alternate_route['route']
            
            # Update order with new route
            self.queries.update_order_route(
                order_id=order['order_id'],
                new_route_path=new_route['route_path'],
                new_carriers=new_route['carriers'],
                reason=f"Auto-healing: Port {congested_port} congested. Rerouted via {' → '.join(new_route['route_path'])}"
            )
            
            # Notify stakeholders
            self._notify_recovery(
                order_id=order['order_id'],
                action="Route changed",
                details=f"Avoiding {congested_port}, new route: {' → '.join(new_route['route_path'])}"
            )
            
            return {
                "success": True,
                "order_id": order['order_id'],
                "action_taken": "ROUTE_REROUTING",
                "old_route": [order['origin_port'], order['destination_port']],
                "new_route": new_route['route_path'],
                "cost_impact": new_route['total_cost'] - float(order.get('total_freight_cost', 0)),
                "time_saved_days": disruption.get('expected_delay_days', 0) - new_route['total_transit_time']
            }
            
        except Exception as e:
            logger.error(f"Port congestion healing failed: {e}")
            return {
                "success": False,
                "order_id": order['order_id'],
                "error": str(e)
            }
    
    def _heal_plant_capacity(
        self,
        order: Dict[str, Any],
        disruption: Dict[str, Any],
        strategy: str
    ) -> Dict[str, Any]:
        """
        Heal plant capacity issue by switching plant
        Uses Plant Coordinator Agent
        """
        logger.info(f"Healing plant capacity issue for order {order['order_id']}")
        
        try:
            # Find alternate plant
            alternate_plant = self.plant_agent.select_warehouse(
                customer_location=order.get('customer_location', 'Unknown'),
                destination_port=order['destination_port'],
                weight_kg=float(order['weight']),
                exclude_plants=[order['plant_code']]  # Exclude overloaded plant
            )
            
            if not alternate_plant.get('warehouse_code'):
                return {
                    "success": False,
                    "order_id": order['order_id'],
                    "error": "No alternate plant available"
                }
            
            new_plant = alternate_plant['warehouse_code']
            new_origin = alternate_plant['origin_port']
            
            # Update order with new plant and origin
            self.queries.update_order_plant(
                order_id=order['order_id'],
                new_plant=new_plant,
                new_origin_port=new_origin,
                reason=f"Auto-healing: Plant {order['plant_code']} over capacity. Switched to {new_plant}"
            )
            
            # Re-route from new origin
            new_route = self.routing_agent.find_optimal_route(
                origin_port=new_origin,
                destination_port=order['destination_port'],
                mode=order['mode'],
                weight_kg=float(order['weight']),
                priority_mode='balanced'
            )
            
            if new_route['success']:
                self.queries.update_order_route(
                    order_id=order['order_id'],
                    new_route_path=new_route['route']['route_path'],
                    new_carriers=new_route['route']['carriers'],
                    reason=f"Auto-healing: Updated route from new plant {new_plant}"
                )
            
            # Notify stakeholders
            self._notify_recovery(
                order_id=order['order_id'],
                action="Plant switched",
                details=f"{order['plant_code']} → {new_plant} (new origin: {new_origin})"
            )
            
            return {
                "success": True,
                "order_id": order['order_id'],
                "action_taken": "PLANT_REASSIGNMENT",
                "old_plant": order['plant_code'],
                "new_plant": new_plant,
                "new_origin_port": new_origin,
                "route_updated": new_route['success']
            }
            
        except Exception as e:
            logger.error(f"Plant capacity healing failed: {e}")
            return {
                "success": False,
                "order_id": order['order_id'],
                "error": str(e)
            }
    
    def _heal_route_disruption(
        self,
        order: Dict[str, Any],
        disruption: Dict[str, Any],
        strategy: str
    ) -> Dict[str, Any]:
        """
        Heal route disruption (weather, strikes, etc.)
        Uses Routing Agent + Carrier Selection Agent
        """
        logger.info(f"Healing route disruption for order {order['order_id']}")
        
        try:
            affected_segment = disruption.get('affected_segment', {})
            
            # Find new route avoiding disrupted segment
            new_route = self.routing_agent.find_optimal_route(
                origin_port=order['origin_port'],
                destination_port=order['destination_port'],
                mode=order['mode'],
                weight_kg=float(order['weight']),
                priority_mode='reliable',
                exclude_ports=affected_segment.get('ports', []),
                exclude_carriers=affected_segment.get('carriers', [])
            )
            
            if not new_route['success']:
                # Fallback: Try different mode
                alternate_mode = 'AIR' if order['mode'] == 'SEA' else 'SEA'
                new_route = self.routing_agent.find_optimal_route(
                    origin_port=order['origin_port'],
                    destination_port=order['destination_port'],
                    mode=alternate_mode,
                    weight_kg=float(order['weight']),
                    priority_mode='speed'
                )
            
            if not new_route['success']:
                return {
                    "success": False,
                    "order_id": order['order_id'],
                    "error": "No alternate route or mode available"
                }
            
            # Update order
            self.queries.update_order_route(
                order_id=order['order_id'],
                new_route_path=new_route['route']['route_path'],
                new_carriers=new_route['route']['carriers'],
                new_mode=new_route['route'].get('mode', order['mode']),
                reason=f"Auto-healing: Route disruption. New path: {' → '.join(new_route['route']['route_path'])}"
            )
            
            # Notify stakeholders
            self._notify_recovery(
                order_id=order['order_id'],
                action="Emergency reroute",
                details=f"Disruption avoided. New route via {' → '.join(new_route['route']['route_path'])}"
            )
            
            return {
                "success": True,
                "order_id": order['order_id'],
                "action_taken": "EMERGENCY_REROUTE",
                "new_route": new_route['route']['route_path'],
                "mode_changed": new_route['route'].get('mode') != order['mode'],
                "additional_cost": new_route['route']['total_cost'],
                "recovery_eta": new_route['route']['total_transit_time']
            }
            
        except Exception as e:
            logger.error(f"Route disruption healing failed: {e}")
            return {
                "success": False,
                "order_id": order['order_id'],
                "error": str(e)
            }
    
    def _notify_recovery(self, order_id: str, action: str, details: str):
        """Send notification about recovery action"""
        try:
            self.queries.create_notification(
                order_id=order_id,
                notification_type='SELF_HEALING_ACTION',
                message=f"🔧 Auto-recovery: {action}",
                details=details,
                severity='INFO'
            )
            logger.info(f"Notification sent for order {order_id}: {action}")
        except Exception as e:
            logger.warning(f"Notification failed: {e}")
    
    def get_healing_history(
        self,
        order_id: str = None,
        days: int = 7
    ) -> List[Dict[str, Any]]:
        """Get history of healing actions"""
        return self.queries.get_healing_history(order_id=order_id, days=days)
    
    def get_disruption_analytics(self, days: int = 30) -> Dict[str, Any]:
        """Get analytics on disruptions and healing effectiveness"""
        return self.queries.get_disruption_analytics(days=days)


__all__ = ['SelfHealingAgent', 'HealingState']
