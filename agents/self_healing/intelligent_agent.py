# agents/self_healing/intelligent_agent.py
from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI

class IntelligentSelfHealingAgent:
    """LLM-powered self-healing with reasoning"""
    
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-4", temperature=0)
        
        # Create tools for the agent
        tools = [
            self._create_analyze_disruption_tool(),
            self._create_find_alternate_carrier_tool(),
            self._create_reroute_shipment_tool(),
            self._create_assess_cost_impact_tool(),
            self._create_notify_stakeholders_tool()
        ]
        
        # Create ReAct agent that can reason and plan
        self.agent = create_react_agent(
            model=self.llm,
            tools=tools,
            state_modifier=SELF_HEALING_SYSTEM_PROMPT
        )
    
    def heal_with_reasoning(self, disruption: Dict[str, Any]) -> Dict[str, Any]:
        """
        Let LLM reason about the best healing approach
        """
        task = f"""
        DISRUPTION DETECTED:
        - Type: {disruption['type']}
        - Severity: {disruption['severity']}
        - Order: {disruption['order_id']}
        - Impact: {disruption['root_cause']}
        
        TASK: Analyze this disruption and execute the optimal recovery plan.
        
        Steps you should consider:
        1. Assess the business impact
        2. Evaluate available recovery options
        3. Select the best strategy based on cost, time, and risk
        4. Execute the recovery action
        5. Notify relevant stakeholders
        
        Use the available tools to gather information and execute actions.
        Explain your reasoning at each step.
        """
        
        # Agent will think through the problem and use tools
        result = self.agent.invoke({"messages": [("user", task)]})
        
        return {
            'success': True,
            'reasoning': result['messages'],
            'actions_taken': self._extract_actions(result),
            'llm_thinking': result['messages']  # See the agent's thought process
        }
