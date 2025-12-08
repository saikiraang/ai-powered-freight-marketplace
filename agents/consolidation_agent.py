import os
from datetime import datetime, timedelta
from typing import Dict, List, Literal
import json
from decimal import Decimal  # For PostgreSQL numeric handling
from sqlalchemy import text  # Add this import

# Import config module
from config import config

# LangGraph imports
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import MemorySaver

# LangChain core
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import tool

# --- 1. Initialize Database Connection ---
print("\n🚀 Initializing Consolidation Agent")
print("="*80)

if not config.initialize_database():
    print("❌ Failed to connect to database. Exiting.")
    exit(1)

if not config.llm:
    print("❌ Failed to initialize LLM. Exiting.")
    exit(1)

# Access initialized variables
live_db = config.live_db
llm = config.llm

print("="*80 + "\n")


# --- 2. Helper Function for Safe Result Parsing ---

def parse_db_result(result_str: str) -> List[tuple]:
    """
    Safely parse database results that may contain Decimal objects.
    
    Args:
        result_str: String representation of database result
    
    Returns:
        List of tuples with parsed data
    """
    if not result_str or result_str == "[]":
        return []
    
    try:
        # Safe eval with restricted namespace
        parsed = eval(result_str, {"__builtins__": {}, "Decimal": Decimal})
        
        # Convert Decimals to floats for easier handling
        cleaned_rows = []
        for row in parsed:
            if isinstance(row, tuple):
                cleaned_row = tuple(
                    float(val) if isinstance(val, Decimal) else val 
                    for val in row
                )
                cleaned_rows.append(cleaned_row)
        
        return cleaned_rows
        
    except Exception as e:
        print(f"⚠️  Parse error: {e}")
        return []


# --- 3. Define Custom State ---

class ConsolidationState(MessagesState):
    """Extended state for consolidation workflow"""
    order_data: Dict
    candidate_orders: List[Dict]
    savings_analysis: Dict
    decision: str
    consolidation_group_id: str
    next_action: str
    reasoning: str


# --- 4. Define Tools ---

@tool
def execute_sql_query(query: str) -> str:
    """
    Execute a SQL query against the orders database.
    
    Args:
        query: Valid SQL SELECT or UPDATE query
    
    Returns:
        Query results as JSON string
    """
    try:
        # Use the engine directly for UPDATE/INSERT queries
        query_upper = query.strip().upper()
        
        if query_upper.startswith(('UPDATE', 'INSERT', 'DELETE')):
            # For write operations, use engine directly
            from sqlalchemy import text
            with config.engine.connect() as conn:
                result = conn.execute(text(query))
                conn.commit()  # Commit the transaction
                
                return json.dumps({
                    "success": True,
                    "data": f"Affected {result.rowcount} rows",
                    "rowcount": result.rowcount,
                    "query": query[:100]
                })
        else:
            # For SELECT queries, use SQLDatabase wrapper
            result = config.live_db.run(query)
            return json.dumps({
                "success": True, 
                "data": str(result),
                "query": query[:100]
            })
            
    except Exception as e:
        return json.dumps({
            "success": False, 
            "error": str(e),
            "query": query[:100]
        })

@tool
def calculate_consolidation_savings(orders_json: str) -> str:
    """
    Calculate potential cost savings from consolidating orders.
    
    Args:
        orders_json: JSON array of orders with weight and mode fields
    
    Returns:
        JSON with savings analysis
    """
    try:
        orders = json.loads(orders_json)
        
        COST_PER_KG = {
            'TRUCK': 2.5,
            'RAIL': 1.8,
            'AIR': 8.0,
            'OCEAN': 1.2
        }
        
        CONSOLIDATION_DISCOUNT = 0.15  # 15% discount
        
        total_weight = sum(order.get('weight', 0) for order in orders)
        standalone_cost = sum(
            order.get('weight', 0) * COST_PER_KG.get(order.get('mode', 'TRUCK'), 2.5)
            for order in orders
        )
        
        consolidated_cost = standalone_cost * (1 - CONSOLIDATION_DISCOUNT)
        savings = standalone_cost - consolidated_cost
        
        return json.dumps({
            "success": True,
            "total_weight": total_weight,
            "order_count": len(orders),
            "standalone_cost": round(standalone_cost, 2),
            "consolidated_cost": round(consolidated_cost, 2),
            "savings": round(savings, 2),
            "savings_percentage": round((savings / standalone_cost) * 100, 2) if standalone_cost > 0 else 0
        })
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        })


# --- 5. Define Graph Nodes ---

def search_matches_node(state: ConsolidationState) -> ConsolidationState:
    """Node: Search database for consolidation candidates"""
    print("\n🔍 [NODE] Searching for consolidation matches...")
    
    order = state["order_data"]
    order_dt = datetime.fromisoformat(order['order_date'])
    time_window_start = (order_dt - timedelta(hours=24)).isoformat()
    time_window_end = (order_dt + timedelta(hours=24)).isoformat()
    
    query = f"""
    SELECT order_id, weight, mode, unit_quantity, order_date::text
    FROM orders 
    WHERE customer = '{order['customer']}'
        AND destination_port = '{order['destination_port']}'
        AND service_level = '{order['service_level']}'
        AND status = 'pending'
        AND order_date BETWEEN '{time_window_start}' AND '{time_window_end}'
        AND order_id != '{order['order_id']}'
    ORDER BY order_date ASC
    LIMIT 10;
    """
    
    try:
        result_json = execute_sql_query.invoke(query)
        result = json.loads(result_json)
        
        candidates = []
        if result.get("success"):
            data_str = result.get("data", "")
            
            if data_str and data_str != "[]":
                rows = parse_db_result(data_str)
                for row in rows:
                    if len(row) >= 5:
                        candidates.append({
                            "order_id": row[0],
                            "weight": float(row[1]),
                            "mode": row[2],
                            "unit_quantity": int(row[3]),
                            "order_date": str(row[4])
                        })
        
        message = AIMessage(content=f"Found {len(candidates)} potential matches.")
        print(f"   ✓ Found {len(candidates)} candidate orders")
        
        # FIX: Change "analyze" to "analyze_savings"
        return {
            "messages": [message],
            "candidate_orders": candidates,
            "next_action": "analyze_savings" if len(candidates) > 0 else "ship_standalone"
        }
        
    except Exception as e:
        error_msg = AIMessage(content=f"Search error: {str(e)}")
        print(f"   ✗ Error: {e}")
        return {
            "messages": [error_msg],
            "candidate_orders": [],
            "next_action": "ship_standalone"
        }



def analyze_savings_node(state: ConsolidationState) -> ConsolidationState:
    """Node: Calculate potential savings"""
    print("\n💰 [NODE] Analyzing consolidation savings...")
    
    all_orders = [state["order_data"]] + state["candidate_orders"]
    orders_json = json.dumps(all_orders)
    
    result_json = calculate_consolidation_savings.invoke(orders_json)
    result = json.loads(result_json)
    
    if result.get("success"):
        savings_pct = result.get("savings_percentage", 0)
        savings_amt = result.get("savings", 0)
        
        message = AIMessage(content=f"Savings: {savings_pct}% (${savings_amt})")
        print(f"   ✓ Savings: {savings_pct}% (${savings_amt})")
        
        should_consolidate = savings_pct > 10 and len(all_orders) >= 2
        
        return {
            "messages": [message],
            "savings_analysis": result,
            "next_action": "consolidate" if should_consolidate else "ship_standalone",
            "reasoning": f"Consolidating {len(all_orders)} orders saves {savings_pct}%" if should_consolidate 
                        else f"Savings of {savings_pct}% below threshold"
        }
    else:
        error_msg = AIMessage(content=f"Calculation failed: {result.get('error')}")
        print(f"   ✗ Calculation failed")
        return {
            "messages": [error_msg],
            "savings_analysis": {},
            "next_action": "ship_standalone",
            "reasoning": "Calculation error"
        }

def consolidate_node(state: ConsolidationState) -> ConsolidationState:
    """Node: Execute consolidation"""
    print("\n📦 [NODE] Consolidating orders...")
    
    order_ids = [state["order_data"]["order_id"]] + [
        o["order_id"] for o in state["candidate_orders"]
    ]
    
    consolidation_id = f"CONSOL-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    
    print(f"   📝 Orders to consolidate: {order_ids}")
    print(f"   🔖 Consolidation ID: {consolidation_id}")
    
    try:
        # Use SQLAlchemy directly with parameterized query
        update_query = text("""
            UPDATE orders 
            SET status = 'consolidated',
                consolidation_group_id = :consol_id
            WHERE order_id = ANY(:order_ids)
        """)
        
        with config.engine.connect() as conn:
            result = conn.execute(
                update_query,
                {
                    "consol_id": consolidation_id,
                    "order_ids": order_ids
                }
            )
            conn.commit()
            
            rows_affected = result.rowcount
            print(f"   📊 Rows affected: {rows_affected}")
            
            if rows_affected > 0:
                message = AIMessage(content=f"✅ Consolidated {rows_affected} orders into {consolidation_id}")
                print(f"   ✓ Successfully consolidated into {consolidation_id}")
                
                return {
                    "messages": [message],
                    "decision": "consolidated",
                    "consolidation_group_id": consolidation_id,
                    "reasoning": f"Consolidated {rows_affected} orders with {state['savings_analysis'].get('savings_percentage', 0)}% savings"
                }
            else:
                error_msg = AIMessage(content="❌ No orders were updated")
                print(f"   ✗ No rows updated - orders may not exist or already processed")
                return {
                    "messages": [error_msg],
                    "decision": "error",
                    "reasoning": "No rows affected by update"
                }
            
    except Exception as e:
        error_msg = AIMessage(content=f"❌ Error: {str(e)}")
        print(f"   ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return {
            "messages": [error_msg],
            "decision": "error",
            "reasoning": str(e)
        }


def ship_standalone_node(state: ConsolidationState) -> ConsolidationState:
    """Node: Ship order standalone"""
    print("\n🚚 [NODE] Shipping order standalone...")
    
    order_id = state["order_data"]["order_id"]
    
    try:
        update_query = text("""
            UPDATE orders 
            SET status = 'shipped'
            WHERE order_id = :order_id
        """)
        
        with config.engine.connect() as conn:
            result = conn.execute(update_query, {"order_id": order_id})
            conn.commit()
            
            rows_affected = result.rowcount
            print(f"   📊 Rows affected: {rows_affected}")
            
            if rows_affected > 0:
                message = AIMessage(content=f"✅ Shipped {order_id} standalone")
                print(f"   ✓ Shipped {order_id}")
                
                return {
                    "messages": [message],
                    "decision": "shipped_standalone",
                    "reasoning": state.get("reasoning", "No consolidation opportunities")
                }
            else:
                error_msg = AIMessage(content=f"❌ Order {order_id} not found")
                print(f"   ✗ Order not found in database")
                return {
                    "messages": [error_msg],
                    "decision": "error",
                    "reasoning": "Order not found in database"
                }
            
    except Exception as e:
        error_msg = AIMessage(content=f"❌ Error: {str(e)}")
        print(f"   ✗ Exception: {e}")
        import traceback
        traceback.print_exc()
        return {
            "messages": [error_msg],
            "decision": "error",
            "reasoning": str(e)
        }


# --- 6. Routing Logic ---

def route_after_search(state: ConsolidationState) -> Literal["analyze_savings", "ship_standalone"]:
    """Route based on candidate results"""
    action = state.get("next_action", "ship_standalone")
    print(f"   → Routing to: {action}")
    return action


def route_after_analysis(state: ConsolidationState) -> Literal["consolidate", "ship_standalone"]:
    """Route based on savings analysis"""
    action = state.get("next_action", "ship_standalone")
    print(f"   → Routing to: {action}")
    return action


# --- 7. Build StateGraph ---

def create_consolidation_graph():
    """Build the LangGraph StateGraph for consolidation workflow"""
    builder = StateGraph(ConsolidationState)
    
    # Add nodes
    builder.add_node("search_matches", search_matches_node)
    builder.add_node("analyze_savings", analyze_savings_node)
    builder.add_node("consolidate", consolidate_node)
    builder.add_node("ship_standalone", ship_standalone_node)
    
    # Define edges
    builder.add_edge(START, "search_matches")
    
    # Conditional routing
    builder.add_conditional_edges(
        "search_matches",
        route_after_search,
        {
            "analyze_savings": "analyze_savings",
            "ship_standalone": "ship_standalone"
        }
    )
    
    builder.add_conditional_edges(
        "analyze_savings",
        route_after_analysis,
        {
            "consolidate": "consolidate",
            "ship_standalone": "ship_standalone"
        }
    )
    
    # Terminal edges
    builder.add_edge("consolidate", END)
    builder.add_edge("ship_standalone", END)
    
    # Compile with checkpointer
    checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)


# --- 8. Process Order Function ---

def process_order(order: Dict) -> Dict:
    """
    Process a freight order through the consolidation workflow.
    
    Args:
        order: Dictionary with order details
    
    Returns:
        Final state after processing
    """
    print(f"\n{'='*80}")
    print(f"🚚 PROCESSING ORDER: {order['order_id']}")
    print(f"{'='*80}")
    print(f"Customer: {order['customer']}")
    print(f"Destination: {order['destination_port']}")
    print(f"Service Level: {order['service_level']}")
    print(f"Weight: {order['weight']} kg")
    print(f"Mode: {order['mode']}")
    print(f"{'='*80}")
    
    graph = create_consolidation_graph()
    
    initial_state = {
        "messages": [HumanMessage(content=f"Process order {order['order_id']}")],
        "order_data": order,
        "candidate_orders": [],
        "savings_analysis": {},
        "decision": "",
        "consolidation_group_id": "",
        "next_action": "",
        "reasoning": ""
    }
    
    config_dict = {"configurable": {"thread_id": order["order_id"]}}
    
    try:
        final_state = graph.invoke(initial_state, config_dict)
        
        print(f"\n{'='*80}")
        print("✅ PROCESSING COMPLETE")
        print(f"{'='*80}")
        print(f"Decision: {final_state.get('decision', 'unknown').upper()}")
        print(f"Consolidation ID: {final_state.get('consolidation_group_id', 'N/A')}")
        print(f"Reasoning: {final_state.get('reasoning', 'N/A')}")
        print(f"{'='*80}\n")
        
        return final_state
        
    except Exception as e:
        print(f"\n❌ Processing Error: {e}")
        return {
            "decision": "error",
            "error": str(e),
            "reasoning": "System error"
        }


# --- 9. Test Function ---
def test_consolidation_agent():
    """
    Test SCENARIO 1: Consolidation Opportunity
    Process order 1447296447 which should consolidate with 1447296448 and 1447296449
    """
    print("\n🧪 TEST: Consolidation Opportunity")
    print("="*80)
    print("Processing: 1447296447")
    print("Expected: Should consolidate with 1447296448 and 1447296449")
    print("="*80)
    
    query = """
    SELECT order_id, customer, destination_port, service_level, 
           weight, mode, unit_quantity, order_date::text
    FROM orders 
    WHERE order_id = '1447296447';
    """
    
    try:
        result = config.live_db.run(query)
        rows = parse_db_result(result)
        
        if not rows:
            print("❌ Order 1447296447 not found. Run the INSERT script first.")
            return None
        
        row = rows[0]
        test_order = {
            'order_id': row[0],
            'customer': row[1],
            'destination_port': row[2],
            'service_level': row[3],
            'weight': float(row[4]),
            'mode': row[5],
            'unit_quantity': int(row[6]),
            'order_date': row[7]
        }
        
        result = process_order(test_order)
        return result
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None

# --- 10. Main Execution ---

if __name__ == "__main__":
    print("\n🚀 Starting LangGraph Consolidation Agent Test")
    print("="*80)
    
    result = test_consolidation_agent()
    
    print("\n✅ Test completed!")
    if result:
        print(f"Decision: {result.get('decision', 'N/A').upper()}")
        print(f"Consolidation ID: {result.get('consolidation_group_id', 'N/A')}")
