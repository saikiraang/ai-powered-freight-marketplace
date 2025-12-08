"""
Disruption Detection Engine
Monitors shipments and identifies issues requiring healing
"""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from database.queries import SelfHealingQueries


logger = logging.getLogger(__name__)


class DisruptionDetector:
    """
    Detects various types of supply chain disruptions
    """
    
    def __init__(self):
        self.queries = SelfHealingQueries()
    
    def scan_active_shipments(self, scan_mode: str = "active_orders") -> List[Dict[str, Any]]:
        """
        Scan all active shipments for disruptions
        
        Args:
            scan_mode: 'active_orders', 'at_risk', 'all'
        
        Returns:
            List of detected disruptions
        """
        disruptions = []
        
        # Get orders to check
        if scan_mode == "at_risk":
            orders = self.queries.get_at_risk_orders()
        elif scan_mode == "all":
            orders = self.queries.get_all_pending_orders()
        else:  # active_orders
            orders = self.queries.get_active_shipments()
        
        logger.info(f"Scanning {len(orders)} orders for disruptions")
        
        for order in orders:
            order_disruptions = self.check_order(order['order_id'])
            if order_disruptions:
                disruptions.append(order_disruptions)
        
        logger.info(f"Found {len(disruptions)} disruptions")
        return disruptions
    
    def check_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """
        Check a single order for disruptions
        
        Returns:
            Disruption details or None if healthy
        """
        try:
            order = self.queries.get_order_details(order_id)
            if not order:
                return None
            
            # Check various disruption types
            checks = [
                self._check_carrier_delay(order),
                self._check_port_congestion(order),
                self._check_plant_capacity(order),
                self._check_route_issues(order),
                self._check_delivery_risk(order)
            ]
            
            # Return first disruption found (highest priority)
            for disruption in checks:
                if disruption:
                    return disruption
            
            return None
            
        except Exception as e:
            logger.error(f"Error checking order {order_id}: {e}")
            return None
    
    def _check_carrier_delay(self, order: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check if carrier is experiencing delays"""
        carrier = order.get('carrier')
        if not carrier or (isinstance(carrier, str) and carrier.strip() == ''):
            return None
        
        # Check carrier performance
        perf = self.queries.get_carrier_recent_performance(carrier, days=7)
        
        if perf and perf.get('on_time_rate', 1.0) < 0.70:
            return {
                'order_id': order['order_id'],
                'type': 'CARRIER_DELAY',
                'severity': 'HIGH' if perf['on_time_rate'] < 0.50 else 'MEDIUM',
                'detected_at': datetime.now(),
                'details': {
                    'carrier': carrier,
                    'on_time_rate': perf['on_time_rate'],
                    'avg_delay_days': perf.get('avg_delay_days', 0)
                },
                'root_cause': f"Carrier {carrier} has {perf['on_time_rate']:.0%} on-time rate (last 7 days)"
            }
        
        return None
    
    def _check_port_congestion(self, order: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check for port congestion"""
        origin = order.get('origin_port')
        destination = order.get('destination_port')
        
        # Check both origin and destination ports
        for port in [origin, destination]:
            if not port or (isinstance(port, str) and not port.strip()):
                continue
            
            congestion = self.queries.get_port_congestion_level(port)
            
            if congestion and congestion.get('congestion_level') in ['HIGH', 'CRITICAL']:
                return {
                    'order_id': order['order_id'],
                    'type': 'PORT_CONGESTION',
                    'severity': congestion['congestion_level'],
                    'detected_at': datetime.now(),
                    'details': {
                        'affected_port': port,
                        'congestion_level': congestion['congestion_level'],
                        'expected_delay_days': congestion.get('expected_delay_days', 0),
                        'waiting_vessels': congestion.get('waiting_vessels', 0)
                    },
                    'root_cause': f"Port {port} has {congestion['congestion_level']} congestion"
                }
        
        return None
    
    def _check_plant_capacity(self, order: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check if plant is over capacity"""
        plant = order.get('plant_code')
        if not plant or (isinstance(plant, str) and not plant.strip()):
            return None
        
        capacity = self.queries.get_plant_capacity_status(plant)
        
        if capacity and capacity.get('capacity_status') == 'OVERLOAD':
            return {
                'order_id': order['order_id'],
                'type': 'PLANT_CAPACITY_ISSUE',
                'severity': 'HIGH',
                'detected_at': datetime.now(),
                'details': {
                    'plant_code': plant,
                    'utilization': capacity.get('overall_utilization', 0),
                    'pending_orders': capacity.get('current_pending_orders', 0),
                    'max_capacity': capacity.get('max_daily_capacity', 0)
                },
                'root_cause': f"Plant {plant} at {capacity['overall_utilization']:.0%} capacity"
            }
        
        return None
    
    def _check_route_issues(self, order: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check for route disruptions (weather, strikes, etc.)"""
        origin = order.get('origin_port')
        destination = order.get('destination_port')
        mode = order.get('mode')
        
        # Add NULL checks - ensure all required fields are present and non-empty
        if not all([origin, destination, mode]):
            return None
        
        if isinstance(origin, str) and not origin.strip():
            return None
        if isinstance(destination, str) and not destination.strip():
            return None
        if isinstance(mode, str) and not mode.strip():
            return None
        
        route_status = self.queries.get_route_status(
            origin=origin,
            destination=destination,
            mode=mode
        )
        
        if route_status and route_status.get('status') == 'DISRUPTED':
            return {
                'order_id': order['order_id'],
                'type': 'ROUTE_DISRUPTION',
                'severity': 'CRITICAL',
                'detected_at': datetime.now(),
                'details': {
                    'affected_segment': route_status.get('affected_segment'),
                    'disruption_reason': route_status.get('reason'),
                    'estimated_duration_hours': route_status.get('duration_hours', 0)
                },
                'root_cause': route_status.get('reason', 'Route disrupted')
            }
        
        return None
    
    def _check_delivery_risk(self, order: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Check if order is at risk of late delivery"""
        promised_date = order.get('promised_delivery_date')
        if not promised_date:
            return None
        
        # Calculate expected delivery based on current transit
        expected_tpt = order.get('predicted_tpt') or order.get('tpt', 0)
        order_date = order.get('order_date', datetime.now())
        
        # Handle case where order_date might be None
        if order_date is None:
            order_date = datetime.now()
        
        expected_delivery = order_date + timedelta(days=expected_tpt)
        
        if expected_delivery > promised_date:
            days_late = (expected_delivery - promised_date).days
            
            return {
                'order_id': order['order_id'],
                'type': 'DELIVERY_RISK',
                'severity': 'CRITICAL' if days_late > 3 else 'HIGH',
                'detected_at': datetime.now(),
                'details': {
                    'promised_date': promised_date.isoformat(),
                    'expected_delivery': expected_delivery.isoformat(),
                    'days_late': days_late,
                    'current_tpt': expected_tpt
                },
                'root_cause': f"Order will be {days_late} days late"
            }
        
        return None
