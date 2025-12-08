"""
Tools for Consolidation Agent
"""
from typing import Dict, List, Any
from database.queries import ConsolidationQueries
from utils.logger import setup_logger

logger = setup_logger("consolidation_tools", "INFO")


class ConsolidationTools:
    """Tools for consolidation operations"""
    
    @staticmethod
    def find_candidates(
        time_window_hours: int,
        customer: str = None,
        destination_port: str = None,
        service_level: str = None
    ) -> List[Dict[str, Any]]:
        """
        Find candidate orders for consolidation
        
        Returns list of orders that could be consolidated
        """
        return ConsolidationQueries.get_consolidation_candidates(
            time_window_hours=time_window_hours,
            customer=customer,
            destination_port=destination_port,
            service_level=service_level
        )
    
    @staticmethod
    def calculate_bulk_rate(
        origin_port: str,
        dest_port: str,
        mode: str,
        service_level: str,
        total_weight: float
    ) -> Dict[str, Any]:
        """Get bulk freight rate for consolidated shipment"""
        return ConsolidationQueries.get_bulk_freight_rate(
            origin_port=origin_port,
            dest_port=dest_port,
            mode=mode,
            service_level=service_level,
            total_weight=total_weight
        )
    
    @staticmethod
    def validate_consolidation(orders: List[Dict]) -> Dict[str, Any]:
        """
        Validate that orders can be consolidated
        
        Returns:
            {
                'valid': bool,
                'reason': str,
                'warnings': List[str]
            }
        """
        if len(orders) < 2:
            return {
                'valid': False,
                'reason': 'Need at least 2 orders to consolidate',
                'warnings': []
            }
        
        warnings = []
        
        # Check same customer
        customers = set(o['customer'] for o in orders)
        if len(customers) > 1:
            return {
                'valid': False,
                'reason': f'Multiple customers: {customers}',
                'warnings': []
            }
        
        # Check same destination
        destinations = set(o['destination_port'] for o in orders)
        if len(destinations) > 1:
            warnings.append(f'Multiple destinations: {destinations}')
        
        # Check weight limits
        total_weight = sum(float(o.get('weight', 0)) for o in orders)
        if total_weight > 15000:  # 15 tons
            warnings.append(f'Total weight {total_weight}kg may exceed carrier limits')
        
        return {
            'valid': True,
            'reason': 'Validation passed',
            'warnings': warnings
        }
