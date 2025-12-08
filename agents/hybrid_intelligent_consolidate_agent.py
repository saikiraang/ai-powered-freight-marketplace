import os
from datetime import datetime, timedelta
from typing import Dict, List, Literal, Any
import json
from decimal import Decimal
from sqlalchemy import text
import re

# Import config module
from config import config

# LangGraph imports
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.memory import MemorySaver

# LangChain core
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import tool

# --- 1. Initialize ---
print("\n🤖 Initializing Hybrid Intelligent Agent")
print("="*80)

if not config.initialize_database():
    print("❌ Failed to connect to database. Exiting.")
    exit(1)

if not config.llm:
    print("❌ Failed to initialize LLM. Exiting.")
    exit(1)

live_db = config.live_db
llm = config.llm
engine = config.engine

print("="*80 + "\n")


# --- 2. Helper Functions ---

def parse_db_result(result_str: str) -> List[tuple]:
    """Safely parse database results with Decimal handling"""
    if not result_str or result_str == "[]":
        return []
    
    try:
        parsed = eval(result_str, {"__builtins__": {}, "Decimal": Decimal})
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


def classify_query_complexity(query: str) -> str:
    """
    Classify if query is simple (rule-based) or complex (needs LLM)
    
    Simple queries:
    - Process order X
    - Consolidate orders
    - Find matches for order X
    
    Complex queries:
    - Which orders should I prioritize?
    - Why is this order expensive?
    - What's the best consolidation strategy?
    """
    query_lower = query.lower()
    
    # Simple patterns
    simple_patterns = [
        r'process order \d+',
        r'consolidate order \d+',
        r'find matches for \d+',
        r'ship order \d+',
        r'status of \d+'
    ]
    
    for pattern in simple_patterns:
        if re.search(pattern, query_lower):
            return "simple"
    
    # Complex patterns
    complex_keywords = [
        'why', 'explain', 'analyze', 'recommend', 'suggest',
        'best', 'optimize', 'should i', 'compare', 'prioritize',
        'expensive', 'cheap', 'cost effective', 'strategy'
    ]
    
    if any(keyword in query_lower for keyword in complex_keywords):
        return "complex"
    
    # Default to complex if uncertain
    return "complex"


# --- 3. Extended State ---

class IntelligentAgentState(MessagesState):
    """Extended state for intelligent query handling"""
    query: str                      # Natural language query
    query_type: str                 # "simple" or "complex"
    extracted_order_id: str         # Extracted from query
    order_data: Dict                # Order being processed
    candidate_orders: List[Dict]    # Matching orders
    analysis_results: Dict          # LLM analysis or rule results
    savings_analysis: Dict          # Cost analysis
    decision: str                   # Final decision
    consolidation_group_id: str     # Group ID if consolidated
    next_action: str               # Routing control
    reasoning: str                 # Human-readable explanation
    response: str                  # Final response to user


# --- 4. Tools ---

@tool
def execute_sql_query(query: str) -> str:
    """Execute SQL query - handles SELECT and UPDATE"""
    try:
        query_upper = query.strip().upper()
        
        if query_upper.startswith(('UPDATE', 'INSERT', 'DELETE')):
            with config.engine.connect() as conn:
                result = conn.execute(text(query))
                conn.commit()
                return json.dumps({
                    "success": True,
                    "data": f"Affected {result.rowcount} rows",
                    "rowcount": result.rowcount
                })
        else:
            result = config.live_db.run(query)
            return json.dumps({
                "success": True, 
                "data": str(result)
            })
    except Exception as e:
        return json.dumps({
            "success": False, 
            "error": str(e)
        })


# Just add these two updated functions to your existing file

@tool
def get_order_details(order_id: str) -> str:
    """Fetch order details - compatible with basic schema"""
    query = f"""
    SELECT 
        order_id, 
        order_date::text, 
        customer, 
        destination_port, 
        mode, 
        service_level,
        COALESCE(unit_quantity, 0) as unit_quantity,
        weight, 
        status,
        COALESCE(consolidation_group_id, '') as consolidation_group_id
    FROM orders 
    WHERE order_id = '{order_id}';
    """
    
    try:
        result_json = execute_sql_query.invoke(query)
        result = json.loads(result_json)
        
        if result.get("success"):
            rows = parse_db_result(result.get("data", ""))
            if rows and len(rows) > 0:
                row = rows[0]
                
                mode = row[4]
                weight = float(row[7])
                unit_qty = int(row[6]) if row[6] else 0
                
                # Calculate costs
                freight_rate = {
                    'AIR': 8.0,
                    'TRUCK': 2.5,
                    'RAIL': 1.8,
                    'OCEAN': 1.2
                }.get(mode, 2.0)
                
                total_freight = weight * freight_rate
                storage_per_unit = 1.919808
                total_storage = unit_qty * storage_per_unit
                total_landed = total_freight + total_storage
                
                order = {
                    "order_id": row[0],
                    "order_date": row[1],
                    "customer": row[2],
                    "destination_port": row[3],
                    "mode": mode,
                    "service_level": row[5],
                    "unit_quantity": unit_qty,
                    "weight": weight,
                    "status": row[8],
                    "consolidation_group_id": row[9] if row[9] else None,
                    "freight_rate": freight_rate,
                    "total_freight_cost": total_freight,
                    "storage_cost_per_unit": storage_per_unit,
                    "total_storage_cost": total_storage,
                    "total_landed_cost": total_landed,
                    "product_id": "",
                    "plant_code": "",
                    "origin_port": "",
                    "carrier": "",
                    "tpt": 1,
                    "ship_ahead_day_count": 0,
                    "ship_late_day_count": 0
                }
                
                return json.dumps({"success": True, "order": order})
        
        return json.dumps({"success": False, "error": f"Order {order_id} not found"})
        
    except Exception as e:
        print(f"⚠️  Error: {e}")
        import traceback
        traceback.print_exc()
        return json.dumps({"success": False, "error": str(e)})


@tool
def calculate_advanced_savings(orders_json: str) -> str:
    """Calculate savings with storage and freight costs"""
    try:
        orders = json.loads(orders_json)
        
        # Calculate total costs
        total_landed_cost = sum(o.get('total_landed_cost', 0) for o in orders)
        total_freight = sum(o.get('total_freight_cost', 0) for o in orders)
        total_storage = sum(o.get('total_storage_cost', 0) for o in orders)
        total_weight = sum(o.get('weight', 0) for o in orders)
        
        # Consolidation benefits
        # - Freight discount: 15%
        # - Storage savings: 10% (consolidated handling)
        # - Admin savings: $50 per consolidated shipment
        
        consolidated_freight = total_freight * 0.85
        consolidated_storage = total_storage * 0.90
        admin_savings = 50 if len(orders) > 1 else 0
        
        consolidated_cost = consolidated_freight + consolidated_storage - admin_savings
        standalone_cost = total_freight + total_storage
        
        savings = standalone_cost - consolidated_cost
        savings_pct = (savings / standalone_cost * 100) if standalone_cost > 0 else 0
        
        return json.dumps({
            "success": True,
            "order_count": len(orders),
            "total_weight": round(total_weight, 2),
            "standalone_cost": round(standalone_cost, 2),
            "consolidated_cost": round(consolidated_cost, 2),
            "savings": round(savings, 2),
            "savings_percentage": round(savings_pct, 2),
            "breakdown": {
                "freight_savings": round(total_freight * 0.15, 2),
                "storage_savings": round(total_storage * 0.10, 2),
                "admin_savings": admin_savings
            }
        })
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})


# --- 5. Graph Nodes ---

def query_classification_node(state: IntelligentAgentState) -> IntelligentAgentState:
    """
    Node: Classify the query and extract order ID if present
    """
    print("\n🔍 [NODE] Classifying query...")
    
    query = state["query"]
    query_type = classify_query_complexity(query)
    
    # Extract order ID using regex
    order_id_match = re.search(r'\b(144\d{7})\b', query)
    extracted_order_id = order_id_match.group(1) if order_id_match else None
    
    print(f"   📝 Query: {query[:80]}...")
    print(f"   🏷️  Type: {query_type.upper()}")
    print(f"   🔢 Order ID: {extracted_order_id or 'None'}")
    
    return {
        "messages": [AIMessage(content=f"Classified as {query_type} query")],
        "query_type": query_type,
        "extracted_order_id": extracted_order_id,
        "next_action": "llm_analysis" if query_type == "complex" else "fetch_order"
    }


def fetch_order_node(state: IntelligentAgentState) -> IntelligentAgentState:
    """
    Node: Fetch order details for rule-based processing
    """
    print("\n📦 [NODE] Fetching order details...")
    
    order_id = state["extracted_order_id"]
    
    if not order_id:
        return {
            "next_action": "llm_analysis",
            "reasoning": "No order ID provided, need LLM to understand query"
        }
    
    result_json = get_order_details.invoke(order_id)
    result = json.loads(result_json)
    
    if result.get("success"):
        order = result["order"]
        print(f"   ✓ Found order: {order['order_id']}")
        print(f"      Customer: {order['customer']}")
        print(f"      Weight: {order['weight']} kg")
        print(f"      Cost: ${order['total_landed_cost']}")
        
        return {
            "order_data": order,
            "next_action": "search_matches"
        }
    else:
        return {
            "next_action": "error_response",
            "reasoning": f"Order {order_id} not found"
        }


def llm_analysis_node(state: IntelligentAgentState) -> IntelligentAgentState:
    """
    Node: Use LLM for complex query analysis
    """
    print("\n🤖 [NODE] LLM analyzing query...")
    
    query = state["query"]
    
    # Fetch relevant context from database
    context_query = """
    SELECT 
        COUNT(*) as total_orders,
        COUNT(DISTINCT customer) as total_customers,
        SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending_orders,
        AVG(total_landed_cost) as avg_cost,
        SUM(weight) as total_weight
    FROM orders;
    """
    
    context_result = execute_sql_query.invoke(context_query)
    context_data = json.loads(context_result)
    
    # Build comprehensive prompt
    system_prompt = """You are an expert freight logistics analyst with deep knowledge of:
- Supply chain optimization
- Cost analysis and consolidation strategies
- Customer service and delivery timing
- Risk assessment and mitigation

Your role is to analyze freight orders and provide actionable recommendations."""

    user_prompt = f"""**User Query:** {query}

**Database Context:**
{context_data.get('data', 'No context available')}

**Available Actions:**
1. Search for consolidation opportunities
2. Analyze cost drivers
3. Recommend optimization strategies
4. Explain order status or decisions

**Your Task:**
Analyze the query and provide:
1. **Understanding**: What is the user asking?
2. **Action Plan**: What should we do? (search database, consolidate, explain, etc.)
3. **Reasoning**: Why this approach?
4. **Next Steps**: What specific actions to take?

Be specific and actionable."""

    try:
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ])
        
        content = response.content
        print(f"   🤖 LLM Response: {content[:200]}...")
        
        # Determine next action from LLM response
        content_lower = content.lower()
        
        if "consolidate" in content_lower or "consolidation" in content_lower:
            next_action = "fetch_order" if state["extracted_order_id"] else "search_matches"
        elif "search" in content_lower or "find" in content_lower:
            next_action = "search_matches"
        elif "explain" in content_lower or "analyze" in content_lower:
            next_action = "generate_response"
        else:
            next_action = "generate_response"
        
        return {
            "messages": [response],
            "analysis_results": {"llm_response": content},
            "next_action": next_action,
            "reasoning": content
        }
        
    except Exception as e:
        print(f"   ✗ LLM Error: {e}")
        return {
            "next_action": "error_response",
            "reasoning": f"LLM analysis failed: {str(e)}"
        }


def search_matches_node(state: IntelligentAgentState) -> IntelligentAgentState:
    """
    Node: Search for consolidation candidates
    """
    print("\n🔍 [NODE] Searching for consolidation matches...")
    
    order = state.get("order_data")
    
    if not order:
        # If no specific order, find all pending orders
        query = """
        SELECT order_id, customer, destination_port, mode, weight, order_date::text
        FROM orders 
        WHERE status = 'pending'
        ORDER BY order_date DESC
        LIMIT 20;
        """
    else:
        # Find matches for specific order
        order_dt = datetime.fromisoformat(order['order_date'])
        time_start = (order_dt - timedelta(hours=24)).isoformat()
        time_end = (order_dt + timedelta(hours=24)).isoformat()
        
        query = f"""
        SELECT order_id, customer, destination_port, mode, weight, order_date::text
        FROM orders 
        WHERE customer = '{order['customer']}'
            AND destination_port = '{order['destination_port']}'
            AND service_level = '{order['service_level']}'
            AND status = 'pending'
            AND order_date BETWEEN '{time_start}' AND '{time_end}'
            AND order_id != '{order['order_id']}'
        ORDER BY order_date ASC
        LIMIT 10;
        """
    
    result_json = execute_sql_query.invoke(query)
    result = json.loads(result_json)
    
    candidates = []
    if result.get("success"):
        rows = parse_db_result(result.get("data", ""))
        for row in rows:
            if len(row) >= 5:
                # Calculate costs for each candidate
                weight = float(row[4])
                mode = row[3]
                
                freight_rate = {
                    'AIR': 8.0,
                    'TRUCK': 2.5,
                    'RAIL': 1.8,
                    'OCEAN': 1.2
                }.get(mode, 2.0)
                
                candidates.append({
                    "order_id": row[0],
                    "customer": row[1],
                    "destination_port": row[2],
                    "mode": mode,
                    "weight": weight,
                    "order_date": str(row[5]) if len(row) > 5 else None,
                    "freight_rate": freight_rate,
                    "total_freight_cost": weight * freight_rate,
                    "storage_cost_per_unit": 1.919808,
                    "total_storage_cost": 0,  # No unit_quantity in basic schema
                    "total_landed_cost": weight * freight_rate
                })
    
    print(f"   ✓ Found {len(candidates)} candidate orders")
    
    return {
        "candidate_orders": candidates,
        "next_action": "analyze_savings" if candidates and order else "generate_response"
    }



def analyze_savings_node(state: IntelligentAgentState) -> IntelligentAgentState:
    """
    Node: Calculate advanced savings with all cost factors
    """
    print("\n💰 [NODE] Analyzing savings...")
    
    order = state["order_data"]
    candidates = state["candidate_orders"]
    
    all_orders = [order] + candidates
    
    result_json = calculate_advanced_savings.invoke(json.dumps(all_orders))
    result = json.loads(result_json)
    
    if result.get("success"):
        savings_pct = result.get("savings_percentage", 0)
        savings_amt = result.get("savings", 0)
        
        print(f"   ✓ Savings: {savings_pct}% (${savings_amt})")
        print(f"      Freight savings: ${result['breakdown']['freight_savings']}")
        print(f"      Storage savings: ${result['breakdown']['storage_savings']}")
        print(f"      Admin savings: ${result['breakdown']['admin_savings']}")
        
        # Decision logic with LLM for marginal cases
        if savings_pct > 15:
            # Clear win - consolidate
            next_action = "consolidate"
            reasoning = f"High savings ({savings_pct}%) - auto-consolidate"
        elif savings_pct < 5:
            # Not worth it - ship standalone
            next_action = "ship_standalone"
            reasoning = f"Low savings ({savings_pct}%) - ship standalone"
        else:
            # Marginal case (5-15%) - ask LLM
            next_action = "llm_decision"
            reasoning = f"Marginal savings ({savings_pct}%) - consulting LLM"
        
        print(f"   → Decision path: {next_action}")
        
        return {
            "savings_analysis": result,
            "next_action": next_action,
            "reasoning": reasoning
        }
    else:
        return {
            "next_action": "error_response",
            "reasoning": "Savings calculation failed"
        }


def llm_decision_node(state: IntelligentAgentState) -> IntelligentAgentState:
    """
    Node: LLM makes final decision for marginal cases
    """
    print("\n🤖 [NODE] LLM making consolidation decision...")
    
    order = state["order_data"]
    candidates = state["candidate_orders"]
    savings = state["savings_analysis"]
    
    prompt = f"""**Consolidation Decision for Marginal Case**

**Current Order:**
- ID: {order['order_id']}
- Customer: {order['customer']}
- Destination: {order['destination_port']}
- Weight: {order['weight']} kg
- Landed Cost: ${order['total_landed_cost']}

**Matching Orders:** {len(candidates)} pending
{chr(10).join([f"- {c['order_id']}: {c['weight']} kg, ${c['total_landed_cost']}" for c in candidates[:5]])}

**Financial Analysis:**
- Standalone Cost: ${savings.get('standalone_cost', 0)}
- Consolidated Cost: ${savings.get('consolidated_cost', 0)}
- Savings: ${savings.get('savings', 0)} ({savings.get('savings_percentage', 0)}%)
- Breakdown:
  * Freight savings: ${savings.get('breakdown', {}).get('freight_savings', 0)}
  * Storage savings: ${savings.get('breakdown', {}).get('storage_savings', 0)}
  * Admin savings: ${savings.get('breakdown', {}).get('admin_savings', 0)}

**Context:**
- Savings are marginal (5-15% range)
- Standard threshold: 10%
- Customer may value speed over cost

**Your Decision:**
Should we CONSOLIDATE or SHIP_STANDALONE?

Consider:
1. Cost-benefit ratio
2. Delivery timing impact
3. Customer satisfaction
4. Operational complexity

Provide: CONSOLIDATE or SHIP_STANDALONE with brief reasoning."""

    try:
        response = llm.invoke([
            SystemMessage(content="You are a logistics optimization expert."),
            HumanMessage(content=prompt)
        ])
        
        content = response.content.lower()
        
        if "consolidate" in content and "standalone" not in content:
            next_action = "consolidate"
        else:
            next_action = "ship_standalone"
        
        print(f"   🤖 LLM Decision: {next_action.upper()}")
        print(f"   💭 Reasoning: {response.content[:150]}...")
        
        return {
            "messages": [response],
            "next_action": next_action,
            "reasoning": response.content
        }
        
    except Exception as e:
        print(f"   ✗ LLM Error, defaulting to rules: {e}")
        # Fallback to 10% threshold
        savings_pct = savings.get('savings_percentage', 0)
        next_action = "consolidate" if savings_pct > 10 else "ship_standalone"
        return {
            "next_action": next_action,
            "reasoning": f"LLM unavailable, used {savings_pct}% vs 10% threshold"
        }

def consolidate_node(state: IntelligentAgentState) -> IntelligentAgentState:
    """
    Node: Execute consolidation
    """
    print("\n📦 [NODE] Consolidating orders...")
    
    order = state["order_data"]
    candidates = state["candidate_orders"]
    
    order_ids = [order["order_id"]] + [c["order_id"] for c in candidates]
    consolidation_id = f"CONSOL-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    
    print(f"   📝 Consolidating: {order_ids}")
    print(f"   🔖 Group ID: {consolidation_id}")
    
    try:
        # Simplified query without updated_at
        update_query = text("""
            UPDATE orders 
            SET status = 'consolidated',
                consolidation_group_id = :consol_id
            WHERE order_id = ANY(:order_ids)
        """)
        
        with config.engine.connect() as conn:
            result = conn.execute(
                update_query,
                {"consol_id": consolidation_id, "order_ids": order_ids}
            )
            conn.commit()
            
            if result.rowcount > 0:
                print(f"   ✓ Consolidated {result.rowcount} orders")
                
                return {
                    "decision": "consolidated",
                    "consolidation_group_id": consolidation_id,
                    "next_action": "generate_response",
                    "reasoning": f"Successfully consolidated {result.rowcount} orders with {state['savings_analysis'].get('savings_percentage', 0)}% savings"
                }
            else:
                return {
                    "decision": "error",
                    "next_action": "error_response",
                    "reasoning": "No orders were updated"
                }
    
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return {
            "decision": "error",
            "next_action": "error_response",
            "reasoning": str(e)
        }


def ship_standalone_node(state: IntelligentAgentState) -> IntelligentAgentState:
    """
    Node: Ship order standalone
    """
    print("\n🚚 [NODE] Shipping standalone...")
    
    order = state["order_data"]
    order_id = order["order_id"]
    
    try:
        # Simplified query without updated_at
        update_query = text("""
            UPDATE orders 
            SET status = 'shipped'
            WHERE order_id = :order_id
        """)
        
        with config.engine.connect() as conn:
            result = conn.execute(update_query, {"order_id": order_id})
            conn.commit()
            
            if result.rowcount > 0:
                print(f"   ✓ Shipped {order_id}")
                
                return {
                    "decision": "shipped_standalone",
                    "next_action": "generate_response",
                    "reasoning": state.get("reasoning", "Shipped as standalone order")
                }
            else:
                return {
                    "decision": "error",
                    "next_action": "error_response",
                    "reasoning": "Order not found"
                }
    
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return {
            "decision": "error",
            "next_action": "error_response",
            "reasoning": str(e)
        }


def generate_response_node(state: IntelligentAgentState) -> IntelligentAgentState:
    """
    Node: Generate final user-friendly response
    """
    print("\n💬 [NODE] Generating response...")
    
    query_type = state.get("query_type")
    decision = state.get("decision")
    reasoning = state.get("reasoning", "")
    
    if query_type == "complex":
        # LLM already provided detailed response
        analysis = state.get("analysis_results", {})
        llm_response = analysis.get("llm_response", reasoning)
        
        response = f"""**Analysis Complete**

{llm_response}

**Decision:** {decision.upper() if decision else 'Analysis provided'}
"""
    else:
        # Generate structured response for simple queries
        order = state.get("order_data", {})
        savings = state.get("savings_analysis", {})
        consol_id = state.get("consolidation_group_id")
        
        if decision == "consolidated":
            response = f"""✅ **Consolidation Successful**

**Order ID:** {order.get('order_id')}
**Consolidation Group:** {consol_id}

**Financial Impact:**
- Savings: ${savings.get('savings', 0)} ({savings.get('savings_percentage', 0)}%)
- Orders Consolidated: {savings.get('order_count', 0)}
- Total Weight: {savings.get('total_weight', 0)} kg

**Reasoning:** {reasoning}
"""
        elif decision == "shipped_standalone":
            response = f"""📦 **Shipped as Standalone**

**Order ID:** {order.get('order_id')}
**Customer:** {order.get('customer')}
**Destination:** {order.get('destination_port')}

**Reasoning:** {reasoning}
"""
        else:
            response = f"""ℹ️ **Query Response**

{reasoning}

{f"**Order Details:** {json.dumps(order, indent=2)}" if order else ""}
{f"**Found Orders:** {len(state.get('candidate_orders', []))}" if state.get('candidate_orders') else ""}
"""
    
    print(f"   ✓ Response generated")
    
    return {
        "response": response,
        "messages": [AIMessage(content=response)]
    }


def error_response_node(state: IntelligentAgentState) -> IntelligentAgentState:
    """
    Node: Handle errors
    """
    print("\n❌ [NODE] Error occurred")
    
    reasoning = state.get("reasoning", "An error occurred")
    
    response = f"""❌ **Error**

{reasoning}

Please check your query and try again.
"""
    
    return {
        "response": response,
        "decision": "error"
    }


# --- 6. Routing Functions ---

def route_after_classification(state: IntelligentAgentState) -> Literal["llm_analysis", "fetch_order"]:
    """Route based on query complexity"""
    action = state.get("next_action", "llm_analysis")
    print(f"   → Routing to: {action}")
    return action


def route_after_fetch(state: IntelligentAgentState) -> Literal["search_matches", "llm_analysis", "error_response"]:
    """Route after fetching order"""
    action = state.get("next_action", "search_matches")
    print(f"   → Routing to: {action}")
    return action


def route_after_llm_analysis(state: IntelligentAgentState) -> Literal["fetch_order", "search_matches", "generate_response", "error_response"]:
    """Route after LLM analysis"""
    action = state.get("next_action", "generate_response")
    print(f"   → Routing to: {action}")
    return action


def route_after_search(state: IntelligentAgentState) -> Literal["analyze_savings", "generate_response"]:
    """Route after search"""
    action = state.get("next_action", "generate_response")
    print(f"   → Routing to: {action}")
    return action


def route_after_analysis(state: IntelligentAgentState) -> Literal["consolidate", "ship_standalone", "llm_decision", "error_response"]:
    """Route after savings analysis"""
    action = state.get("next_action", "consolidate")
    print(f"   → Routing to: {action}")
    return action


def route_after_llm_decision(state: IntelligentAgentState) -> Literal["consolidate", "ship_standalone"]:
    """Route after LLM decision"""
    action = state.get("next_action", "consolidate")
    print(f"   → Routing to: {action}")
    return action


# --- 7. Build Graph ---

def create_hybrid_agent_graph():
    """Build hybrid intelligent agent graph"""
    builder = StateGraph(IntelligentAgentState)
    
    # Add all nodes
    builder.add_node("classify_query", query_classification_node)
    builder.add_node("fetch_order", fetch_order_node)
    builder.add_node("llm_analysis", llm_analysis_node)
    builder.add_node("search_matches", search_matches_node)
    builder.add_node("analyze_savings", analyze_savings_node)
    builder.add_node("llm_decision", llm_decision_node)
    builder.add_node("consolidate", consolidate_node)
    builder.add_node("ship_standalone", ship_standalone_node)
    builder.add_node("generate_response", generate_response_node)
    builder.add_node("error_response", error_response_node)
    
    # Define edges
    builder.add_edge(START, "classify_query")
    
    # Classification routes
    builder.add_conditional_edges(
        "classify_query",
        route_after_classification,
        {
            "llm_analysis": "llm_analysis",
            "fetch_order": "fetch_order"
        }
    )
    
    # Fetch order routes
    builder.add_conditional_edges(
        "fetch_order",
        route_after_fetch,
        {
            "search_matches": "search_matches",
            "llm_analysis": "llm_analysis",
            "error_response": "error_response"
        }
    )
    
    # LLM analysis routes
    builder.add_conditional_edges(
        "llm_analysis",
        route_after_llm_analysis,
        {
            "fetch_order": "fetch_order",
            "search_matches": "search_matches",
            "generate_response": "generate_response",
            "error_response": "error_response"
        }
    )
    
    # Search routes
    builder.add_conditional_edges(
        "search_matches",
        route_after_search,
        {
            "analyze_savings": "analyze_savings",
            "generate_response": "generate_response"
        }
    )
    
    # Analysis routes
    builder.add_conditional_edges(
        "analyze_savings",
        route_after_analysis,
        {
            "consolidate": "consolidate",
            "ship_standalone": "ship_standalone",
            "llm_decision": "llm_decision",
            "error_response": "error_response"
        }
    )
    
    # LLM decision routes
    builder.add_conditional_edges(
        "llm_decision",
        route_after_llm_decision,
        {
            "consolidate": "consolidate",
            "ship_standalone": "ship_standalone"
        }
    )
    
    # Terminal edges
    builder.add_edge("consolidate", "generate_response")
    builder.add_edge("ship_standalone", "generate_response")
    builder.add_edge("generate_response", END)
    builder.add_edge("error_response", END)
    
    return builder.compile(checkpointer=MemorySaver())


# --- 8. Main Interface ---

def process_query(query: str) -> Dict:
    """
    Process natural language query
    
    Examples:
    - "Process order 1447296447"
    - "Why is order 1447296447 expensive?"
    - "What orders should I consolidate?"
    - "Explain the cost of order 1447158015"
    """
    print(f"\n{'='*80}")
    print(f"💬 Query: {query}")
    print(f"{'='*80}")
    
    graph = create_hybrid_agent_graph()
    
    initial_state = {
        "messages": [HumanMessage(content=query)],
        "query": query,
        "query_type": "",
        "extracted_order_id": "",
        "order_data": {},
        "candidate_orders": [],
        "analysis_results": {},
        "savings_analysis": {},
        "decision": "",
        "consolidation_group_id": "",
        "next_action": "",
        "reasoning": "",
        "response": ""
    }
    
    config = {"configurable": {"thread_id": f"query-{datetime.now().timestamp()}"}}
    
    try:
        final_state = graph.invoke(initial_state, config)
        
        print(f"\n{'='*80}")
        print("✅ Processing Complete")
        print(f"{'='*80}")
        print(f"\n{final_state.get('response', 'No response generated')}")
        print(f"\n{'='*80}\n")
        
        return final_state
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return {"response": f"Error: {str(e)}", "decision": "error"}


# --- 9. Test Cases ---

if __name__ == "__main__":
    print("\n🚀 Hybrid Intelligent Agent Ready")
    print("="*80)
    
    # Test cases
    test_queries = [
        # Simple query (rule-based)
        "Process order 1447296447",
        
        # Complex query (LLM reasoning)
        "Why is order 1447296447 more expensive than the others?",
        
        # Analysis query (LLM)
        "What orders should I prioritize for consolidation?",
        
        # Explain query (LLM)
        "Explain the cost breakdown of order 1447158015"
    ]
    
    print("\n📋 Running test queries...\n")
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{'#'*80}")
        print(f"# Test {i}/{len(test_queries)}")
        print(f"{'#'*80}")
        
        result = process_query(query)
        
        if i < len(test_queries):
            input("\nPress Enter for next test...")
    
    print("\n✅ All tests completed!")
