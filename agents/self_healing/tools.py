"""
Self-Healing Agent Tools
"""
from typing import Dict, Any, List
from langchain.tools import tool
import logging

logger = logging.getLogger(__name__)


@tool
def detect_shipment_disruptions(order_id: str = None, scan_mode: str = "active") -> Dict[str, Any]:
    """
    Detect disruptions in active shipments
    
    Args:
        order_id: Specific order to check (optional)
        scan_mode: Scan scope - 'active', 'at_risk', 'all'
    
    Returns:
        Dictionary with detected disruptions
    """
    from agents.self_healing.disruption_detector import DisruptionDetector
    
    detector = DisruptionDetector()
    
    if order_id:
        disruption = detector.check_order(order_id)
        return {
            "success": True,
            "disruptions": [disruption] if disruption else [],
            "count": 1 if disruption else 0
        }
    else:
        disruptions = detector.scan_active_shipments(scan_mode)
        return {
            "success": True,
            "disruptions": disruptions,
            "count": len(disruptions)
        }


@tool
def assess_recovery_options(
    disruption_type: str,
    order_id: str,
    severity: str
) -> Dict[str, Any]:
    """
    Assess available recovery options for a disruption
    
    Args:
        disruption_type: Type of disruption
        order_id: Order ID affected
        severity: Severity level
    
    Returns:
        Dictionary with recovery options ranked by feasibility
    """
    from agents.self_healing.recovery_strategies import RecoveryStrategyEngine
    from database.queries import SelfHealingQueries
    
    queries = SelfHealingQueries()
    engine = RecoveryStrategyEngine()
    
    order = queries.get_order_details(order_id)
    if not order:
        return {"success": False, "error": "Order not found"}
    
    strategy = engine.select_strategy(disruption_type, severity, order)
    
    return {
        "success": True,
        "recommended_strategy": strategy,
        "order_id": order_id,
        "disruption_type": disruption_type,
        "severity": severity
    }


@tool
def execute_recovery_action(
    order_id: str,
    action_type: str,
    action_params: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Execute a recovery action
    
    Args:
        order_id: Order to recover
        action_type: Type of recovery action
        action_params: Action-specific parameters
    
    Returns:
        Execution result
    """
    logger.info(f"Executing {action_type} for order {order_id}")
    
    # This would be implemented based on action type
    return {
        "success": True,
        "order_id": order_id,
        "action_type": action_type,
        "status": "EXECUTED"
    }


@tool
def notify_stakeholders(
    order_id: str,
    notification_type: str,
    message: str,
    recipients: List[str] = None
) -> Dict[str, Any]:
    """
    Send notifications about recovery actions
    
    Args:
        order_id: Order ID
        notification_type: Type of notification
        message: Message content
        recipients: List of recipients (optional)
    
    Returns:
        Notification status
    """
    from database.queries import SelfHealingQueries
    
    queries = SelfHealingQueries()
    
    try:
        queries.create_notification(
            order_id=order_id,
            notification_type=notification_type,
            message=message,
            details={"recipients": recipients or []}
        )
        
        return {
            "success": True,
            "order_id": order_id,
            "notification_sent": True
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
