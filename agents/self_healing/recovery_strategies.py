"""
Recovery Strategy Engine
Selects optimal recovery strategy based on disruption type and context
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class RecoveryStrategyEngine:
    """
    Determines the best recovery strategy for each disruption
    """
    
    # Strategy priority matrix
    STRATEGIES = {
        'CARRIER_DELAY': {
            'HIGH': 'IMMEDIATE_REPLACEMENT',
            'MEDIUM': 'EXPEDITE_CURRENT',
            'LOW': 'MONITOR'
        },
        'PORT_CONGESTION': {
            'CRITICAL': 'EMERGENCY_REROUTE',
            'HIGH': 'ALTERNATIVE_PORT',
            'MEDIUM': 'DELAY_TOLERANCE_CHECK'
        },
        'PLANT_CAPACITY_ISSUE': {
            'HIGH': 'SWITCH_PLANT',
            'MEDIUM': 'QUEUE_OPTIMIZATION',
            'LOW': 'WAIT'
        },
        'ROUTE_DISRUPTION': {
            'CRITICAL': 'MULTI_MODAL_REROUTE',
            'HIGH': 'ALTERNATE_ROUTE',
            'MEDIUM': 'EXPEDITE_SHIPMENT'
        },
        'DELIVERY_RISK': {
            'CRITICAL': 'AIR_FREIGHT_UPGRADE',
            'HIGH': 'EXPEDITE_PROCESSING',
            'MEDIUM': 'CUSTOMER_NOTIFICATION'
        }
    }
    
    def select_strategy(
        self,
        disruption_type: str,
        severity: str,
        order: Dict[str, Any]
    ) -> str:
        """
        Select optimal recovery strategy
        
        Args:
            disruption_type: Type of disruption
            severity: Severity level (CRITICAL, HIGH, MEDIUM, LOW)
            order: Order details for context
        
        Returns:
            Strategy code
        """
        try:
            strategy_map = self.STRATEGIES.get(disruption_type, {})
            strategy = strategy_map.get(severity, 'MANUAL_REVIEW')
            
            # Apply business rules
            strategy = self._apply_business_rules(strategy, order)
            
            logger.info(
                f"Selected strategy {strategy} for {disruption_type} "
                f"(severity: {severity})"
            )
            
            return strategy
            
        except Exception as e:
            logger.error(f"Strategy selection failed: {e}")
            return 'MANUAL_REVIEW'
    
    def _apply_business_rules(self, strategy: str, order: Dict[str, Any]) -> str:
        """Apply business rules to modify strategy"""
    
        # Rule 1: High-priority orders always get aggressive recovery
        if order.get('product_priority') == 'URGENT':
            if strategy == 'MONITOR':
                strategy = 'IMMEDIATE_REPLACEMENT'
    
        # Rule 2: Fragile items prefer stable routes
        if order.get('fragile') and strategy == 'MULTI_MODAL_REROUTE':
            strategy = 'ALTERNATE_ROUTE'
    
        # Rule 3: Temperature-controlled items need fast resolution
        if order.get('temperature_controlled') and strategy in ['WAIT', 'MONITOR']:
            strategy = 'IMMEDIATE_REPLACEMENT'
    
        # Rule 4: Low-value orders tolerate delays
        total_cost = order.get('total_landed_cost')
        if total_cost:  # ← Add NULL check
            try:
                if float(total_cost) < 500 and strategy == 'AIR_FREIGHT_UPGRADE':
                    strategy = 'CUSTOMER_NOTIFICATION'
            except (ValueError, TypeError):
                pass  # Skip if cost is invalid
    
        return strategy

