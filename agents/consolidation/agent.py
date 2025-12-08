"""
Consolidation Agent - Multi-Order Optimization (OpenAI Version)
"""
import os
import time
from typing import Dict, List, Any, TypedDict
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get API keys and config from environment directly
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
OPENAI_TEMPERATURE = float(os.getenv("OPENAI_TEMPERATURE", "0.3"))
OPENAI_MAX_TOKENS = int(os.getenv("OPENAI_MAX_TOKENS", "1500"))

from .tools import ConsolidationTools
from .prompts import ConsolidationPrompts
from .scorer import ConsolidationScorer
from database.queries import ConsolidationQueries
from utils.logger import setup_logger

logger = setup_logger("consolidation_agent", "INFO")

# Rest of the file remains the same...

# ============================================================================
# STATE DEFINITION
# ============================================================================

class ConsolidationState(TypedDict):
    """State for consolidation decision workflow"""
    # Input
    time_window_hours: int
    customer: str
    destination_port: str
    service_level: str
    
    # Candidate orders
    candidate_orders: List[Dict[str, Any]]
    total_candidate_count: int
    
    # Financial analysis
    standalone_cost: float
    consolidated_cost: float
    savings: float
    savings_percentage: float
    
    # Decision
    recommendation: str  # 'CONSOLIDATE', 'SKIP', 'PARTIAL'
    consolidation_group_id: str
    selected_orders: List[str]  # order_ids to consolidate
    excluded_orders: List[str]   # order_ids not consolidated
    
    # Reasoning
    reasoning: str
    confidence: float
    risk_factors: List[str]
    
    # Metadata
    processing_errors: List[str]
    processing_time_ms: int


# ============================================================================
# CONSOLIDATION AGENT
# ============================================================================

class ConsolidationAgent:
    """
    LangGraph-based agent for order consolidation decisions using OpenAI.
    
    Workflow:
    1. Find candidate orders (same customer, destination, service, within window)
    2. Calculate financial impact (standalone vs. consolidated costs)
    3. Evaluate consolidation feasibility (weight limits, time constraints)
    4. Make decision (consolidate, skip, or partial)
    5. Execute consolidation (create group, update orders)
    """
    
    def __init__(self, enable_checkpointing: bool = False):
        """
        Initialize consolidation agent with OpenAI
        
        Args:
            enable_checkpointing: Enable LangGraph state persistence
        """
        self.llm = ChatOpenAI(
            model=OPENAI_MODEL,
            openai_api_key=OPENAI_API_KEY,
            temperature=OPENAI_TEMPERATURE,
            max_tokens=OPENAI_MAX_TOKENS
        )
        
        self.tools = ConsolidationTools()
        self.scorer = ConsolidationScorer()
        self.enable_checkpointing = enable_checkpointing
        
        # Build LangGraph workflow
        self.graph = self._build_graph()
        
        logger.info(f"✅ Consolidation Agent initialized with {OPENAI_MODEL}")
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state machine"""
        
        workflow = StateGraph(ConsolidationState)
        
        # Define nodes
        workflow.add_node("find_opportunities", self._find_opportunities_node)
        workflow.add_node("calculate_savings", self._calculate_savings_node)
        workflow.add_node("evaluate_feasibility", self._evaluate_feasibility_node)
        workflow.add_node("make_decision", self._make_decision_node)
        workflow.add_node("execute_consolidation", self._execute_consolidation_node)
        
        # Define edges
        workflow.set_entry_point("find_opportunities")
        workflow.add_edge("find_opportunities", "calculate_savings")
        workflow.add_edge("calculate_savings", "evaluate_feasibility")
        workflow.add_edge("evaluate_feasibility", "make_decision")
        workflow.add_edge("make_decision", "execute_consolidation")
        workflow.add_edge("execute_consolidation", END)
        
        return workflow.compile()
    
    # ========================================================================
    # NODE IMPLEMENTATIONS
    # ========================================================================
    
    def _find_opportunities_node(self, state: ConsolidationState) -> ConsolidationState:
        """Node 1: Find candidate orders for consolidation"""
        logger.info(f"🔍 Finding consolidation opportunities...")
        
        try:
            candidates = ConsolidationQueries.get_consolidation_candidates(
                time_window_hours=state.get('time_window_hours', 24),
                customer=state.get('customer'),
                destination_port=state.get('destination_port'),
                service_level=state.get('service_level')
            )
            
            state['candidate_orders'] = candidates
            state['total_candidate_count'] = len(candidates)
            
            logger.info(f"✅ Found {len(candidates)} candidate orders")
            
        except Exception as e:
            logger.error(f"❌ Error finding opportunities: {e}")
            state['processing_errors'] = state.get('processing_errors', []) + [str(e)]
            state['candidate_orders'] = []
            state['total_candidate_count'] = 0
        
        return state
    
    def _calculate_savings_node(self, state: ConsolidationState) -> ConsolidationState:
        """Node 2: Calculate financial impact"""
        logger.info(f"💰 Calculating consolidation savings...")
        
        candidates = state['candidate_orders']
        
        if not candidates:
            state['standalone_cost'] = 0
            state['consolidated_cost'] = 0
            state['savings'] = 0
            state['savings_percentage'] = 0
            return state
        
        try:
            # Calculate standalone cost (sum of individual freight costs)
            standalone_cost = sum(
                float(order.get('total_freight_cost', 0) or 0) 
                for order in candidates
            )
            
            # Calculate consolidated cost using bulk rates
            total_weight = sum(float(order.get('weight', 0)) for order in candidates)
            
            # Get bulk rate for total weight
            bulk_rate_info = ConsolidationQueries.get_bulk_freight_rate(
                origin_port=candidates[0]['origin_port'],
                dest_port=candidates[0]['destination_port'],
                mode=candidates[0]['mode'],
                service_level=candidates[0]['service_level'],
                total_weight=total_weight
            )
            
            if bulk_rate_info:
                consolidated_cost = max(
                    bulk_rate_info['rate'] * total_weight,
                    bulk_rate_info['minimum_cost']
                )
            else:
                # No bulk rate available, assume 20% discount
                consolidated_cost = standalone_cost * 0.80
            
            savings = standalone_cost - consolidated_cost
            savings_pct = (savings / standalone_cost * 100) if standalone_cost > 0 else 0
            
            state['standalone_cost'] = round(standalone_cost, 2)
            state['consolidated_cost'] = round(consolidated_cost, 2)
            state['savings'] = round(savings, 2)
            state['savings_percentage'] = round(savings_pct, 2)
            
            logger.info(f"💰 Savings: ${savings:.2f} ({savings_pct:.1f}%)")
            
        except Exception as e:
            logger.error(f"❌ Error calculating savings: {e}")
            state['processing_errors'] = state.get('processing_errors', []) + [str(e)]
            state['standalone_cost'] = 0
            state['consolidated_cost'] = 0
            state['savings'] = 0
            state['savings_percentage'] = 0
        
        return state
    
    def _evaluate_feasibility_node(self, state: ConsolidationState) -> ConsolidationState:
        """Node 3: Evaluate consolidation feasibility"""
        logger.info(f"⚖️ Evaluating feasibility...")
        
        risk_factors = []
        candidates = state['candidate_orders']
        
        if not candidates:
            state['risk_factors'] = ['No candidate orders found']
            return state
        
        try:
            # Check 1: Weight limits
            total_weight = sum(float(order.get('weight', 0)) for order in candidates)
            if total_weight > 10000:  # 10 tons typical max
                risk_factors.append(f"Total weight {total_weight}kg exceeds typical limits")
            
            # Check 2: Time constraints
            from datetime import datetime
            order_dates = [
                datetime.fromisoformat(str(order['order_date'])) if isinstance(order['order_date'], str)
                else order['order_date']
                for order in candidates
            ]
            time_spread_hours = (max(order_dates) - min(order_dates)).total_seconds() / 3600
            
            if time_spread_hours > state.get('time_window_hours', 24):
                risk_factors.append(f"Order spread {time_spread_hours:.1f}h exceeds window")
            
            # Check 3: Urgent orders
            urgent_count = sum(1 for o in candidates if o.get('product_priority') == 'URGENT')
            if urgent_count > 0:
                risk_factors.append(f"{urgent_count} urgent orders may not tolerate delay")
            
            # Check 4: Mixed customers (should not happen, but check)
            unique_customers = set(o['customer'] for o in candidates)
            if len(unique_customers) > 1:
                risk_factors.append(f"Multiple customers detected: {unique_customers}")
            
            # Check 5: Fragile/special handling
            special_count = sum(1 for o in candidates if o.get('fragile') or o.get('temperature_controlled'))
            if special_count > 0:
                risk_factors.append(f"{special_count} orders require special handling")
            
            state['risk_factors'] = risk_factors
            logger.info(f"⚖️ Identified {len(risk_factors)} risk factors")
            
        except Exception as e:
            logger.error(f"❌ Error evaluating feasibility: {e}")
            state['processing_errors'] = state.get('processing_errors', []) + [str(e)]
            state['risk_factors'] = [f"Evaluation error: {str(e)}"]
        
        return state
    
    def _make_decision_node(self, state: ConsolidationState) -> ConsolidationState:
        """Node 4: Make consolidation decision using ML + LLM"""
        logger.info(f"🤔 Making consolidation decision...")
        
        candidates = state['candidate_orders']
        
        if not candidates or len(candidates) < 2:
            state['recommendation'] = 'SKIP'
            state['reasoning'] = 'Not enough orders to consolidate (need at least 2)'
            state['confidence'] = 1.0
            state['selected_orders'] = []
            state['excluded_orders'] = [o['order_id'] for o in candidates]
            return state
        
        # Rule-based decision first
        savings_pct = state.get('savings_percentage', 0)
        risk_factors = state.get('risk_factors', [])
        
        # Decision thresholds
        MIN_SAVINGS_PCT = 15.0
        MAX_RISK_FACTORS = 2
        
        if savings_pct >= MIN_SAVINGS_PCT and len(risk_factors) <= MAX_RISK_FACTORS:
            # Strong case for consolidation
            state['recommendation'] = 'CONSOLIDATE'
            state['confidence'] = 0.85
            state['reasoning'] = f"Strong consolidation opportunity: {savings_pct:.1f}% savings with minimal risk"
            state['selected_orders'] = [o['order_id'] for o in candidates]
            state['excluded_orders'] = []
            
        elif savings_pct < 10.0:
            # Too little savings
            state['recommendation'] = 'SKIP'
            state['confidence'] = 0.90
            state['reasoning'] = f"Insufficient savings ({savings_pct:.1f}% < 10% threshold)"
            state['selected_orders'] = []
            state['excluded_orders'] = [o['order_id'] for o in candidates]
            
        elif len(risk_factors) > 3:
            # Too risky
            state['recommendation'] = 'SKIP'
            state['confidence'] = 0.80
            state['reasoning'] = f"Too many risk factors ({len(risk_factors)}): {', '.join(risk_factors[:2])}"
            state['selected_orders'] = []
            state['excluded_orders'] = [o['order_id'] for o in candidates]
            
        else:
            # Borderline case - ask LLM
            logger.info("🤖 Consulting OpenAI GPT-4 for borderline case...")
            state = self._llm_decision(state)
        
        logger.info(f"✅ Decision: {state['recommendation']} (confidence: {state['confidence']:.2f})")
        return state
    
    def _llm_decision(self, state: ConsolidationState) -> ConsolidationState:
        """Use OpenAI LLM for complex consolidation decisions"""
        
        prompt = ConsolidationPrompts.decision_prompt(
            candidate_count=state['total_candidate_count'],
            savings=state['savings'],
            savings_pct=state['savings_percentage'],
            standalone_cost=state['standalone_cost'],
            consolidated_cost=state['consolidated_cost'],
            risk_factors=state['risk_factors'],
            candidates=state['candidate_orders']
        )
        
        try:
            messages = [
                SystemMessage(content=ConsolidationPrompts.SYSTEM_PROMPT),
                HumanMessage(content=prompt)
            ]
            
            response = self.llm.invoke(messages)
            reasoning = response.content
            
            # Parse LLM response
            reasoning_upper = reasoning.upper()
            if 'CONSOLIDATE' in reasoning_upper and 'NOT' not in reasoning_upper and 'DON\'T' not in reasoning_upper:
                recommendation = 'CONSOLIDATE'
                confidence = 0.75
                selected_orders = [o['order_id'] for o in state['candidate_orders']]
                excluded_orders = []
            elif 'PARTIAL' in reasoning_upper:
                recommendation = 'PARTIAL'
                confidence = 0.70
                # TODO: Implement partial consolidation logic
                selected_orders = [o['order_id'] for o in state['candidate_orders'][:3]]
                excluded_orders = [o['order_id'] for o in state['candidate_orders'][3:]]
            else:
                recommendation = 'SKIP'
                confidence = 0.75
                selected_orders = []
                excluded_orders = [o['order_id'] for o in state['candidate_orders']]
            
            state['recommendation'] = recommendation
            state['confidence'] = confidence
            state['reasoning'] = reasoning
            state['selected_orders'] = selected_orders
            state['excluded_orders'] = excluded_orders
            
            logger.info(f"🤖 OpenAI recommendation: {recommendation}")
            
        except Exception as e:
            logger.error(f"❌ LLM decision error: {e}")
            state['recommendation'] = 'SKIP'
            state['confidence'] = 0.50
            state['reasoning'] = f"LLM error, defaulting to SKIP: {str(e)}"
            state['selected_orders'] = []
            state['excluded_orders'] = [o['order_id'] for o in state['candidate_orders']]
        
        return state
    
    def _execute_consolidation_node(self, state: ConsolidationState) -> ConsolidationState:
        """Node 5: Execute consolidation (create group, update orders)"""
        logger.info(f"⚡ Executing consolidation decision...")
        
        if state['recommendation'] != 'CONSOLIDATE' and state['recommendation'] != 'PARTIAL':
            logger.info("ℹ️ No consolidation to execute (decision was SKIP)")
            return state
        
        if not state.get('selected_orders'):
            logger.warning("⚠️ No orders selected for consolidation")
            return state
        
        try:
            # Generate consolidation group ID
            import uuid
            group_id = f"CONSOL_{uuid.uuid4().hex[:12].upper()}"
            
            candidates = state['candidate_orders']
            selected_ids = state['selected_orders']
            
            # Create consolidation group
            ConsolidationQueries.create_consolidation_group(
                group_id=group_id,
                customer=candidates[0]['customer'],
                destination_port=candidates[0]['destination_port'],
                service_level=candidates[0]['service_level'],
                mode=candidates[0]['mode'],
                total_orders=len(selected_ids),
                total_weight=sum(float(o['weight']) for o in candidates if o['order_id'] in selected_ids),
                standalone_cost=state['standalone_cost'],
                consolidated_cost=state['consolidated_cost'],
                savings=state['savings'],
                savings_percentage=state['savings_percentage'],
                decision_method='consolidation_agent_openai',
                decision_reasoning=state['reasoning'],
                llm_confidence=state['confidence']
            )
            
            # Update orders with consolidation group ID
            ConsolidationQueries.assign_orders_to_group(
                order_ids=selected_ids,
                group_id=group_id
            )
            
            # Log decision
            ConsolidationQueries.log_consolidation_decision(
                group_id=group_id,
                order_ids=selected_ids,
                decision=state['recommendation'],
                reasoning=state['reasoning'],
                confidence=state['confidence'],
                savings=state['savings'],
                processing_time_ms=state.get('processing_time_ms', 0)
            )
            
            state['consolidation_group_id'] = group_id
            logger.info(f"✅ Consolidation executed: {group_id}")
            
        except Exception as e:
            logger.error(f"❌ Execution error: {e}")
            state['processing_errors'] = state.get('processing_errors', []) + [str(e)]
        
        return state
    
    # ========================================================================
    # PUBLIC API
    # ========================================================================
    
    def find_and_execute_opportunities(
        self,
        time_window_hours: int = 24,
        customer: str = None,
        destination_port: str = None,
        service_level: str = None
    ) -> Dict[str, Any]:
        """
        Find and execute consolidation opportunities
        
        Args:
            time_window_hours: Look for orders within this window
            customer: Filter by specific customer (optional)
            destination_port: Filter by destination (optional)
            service_level: Filter by service level (optional)
            
        Returns:
            Dictionary with consolidation results
        """
        start_time = time.time()
        
        logger.info("=" * 70)
        logger.info("🔄 CONSOLIDATION AGENT STARTING (OpenAI GPT-4)")
        logger.info("=" * 70)
        
        # Initialize state
        initial_state = ConsolidationState(
            time_window_hours=time_window_hours,
            customer=customer,
            destination_port=destination_port,
            service_level=service_level,
            candidate_orders=[],
            total_candidate_count=0,
            standalone_cost=0.0,
            consolidated_cost=0.0,
            savings=0.0,
            savings_percentage=0.0,
            recommendation='SKIP',
            consolidation_group_id='',
            selected_orders=[],
            excluded_orders=[],
            reasoning='',
            confidence=0.0,
            risk_factors=[],
            processing_errors=[],
            processing_time_ms=0
        )
        
        try:
            # Run workflow
            final_state = self.graph.invoke(initial_state)
            
            # Calculate processing time
            processing_time_ms = int((time.time() - start_time) * 1000)
            final_state['processing_time_ms'] = processing_time_ms
            
            logger.info("=" * 70)
            logger.info(f"✅ CONSOLIDATION COMPLETE: {final_state['recommendation']}")
            logger.info(f"   Savings: ${final_state['savings']:.2f} ({final_state['savings_percentage']:.1f}%)")
            logger.info(f"   Processing time: {processing_time_ms}ms")
            logger.info("=" * 70)
            
            return dict(final_state)
            
        except Exception as e:
            logger.error(f"❌ Consolidation agent failed: {e}")
            raise
    
    def scan_all_opportunities(self) -> List[Dict[str, Any]]:
        """
        Scan for ALL consolidation opportunities across all customers/destinations
        
        Returns:
            List of consolidation results
        """
        logger.info("🔍 Scanning for ALL consolidation opportunities...")
        
        # Get all unique combinations
        opportunities = ConsolidationQueries.get_all_consolidation_opportunities()
        
        results = []
        for opp in opportunities:
            try:
                result = self.find_and_execute_opportunities(
                    time_window_hours=24,
                    customer=opp['customer'],
                    destination_port=opp['destination_port'],
                    service_level=opp['service_level']
                )
                results.append(result)
            except Exception as e:
                logger.error(f"❌ Error processing opportunity: {e}")
                continue
        
        logger.info(f"✅ Processed {len(results)} consolidation opportunities")
        return results
