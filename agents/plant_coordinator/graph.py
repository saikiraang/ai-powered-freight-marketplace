"""
LangGraph workflow for Plant Coordinator Agent
"""
from langgraph.graph import StateGraph, END
import logging

from agents.plant_coordinator.state import PlantSelectionState
from agents.plant_coordinator.nodes import PlantCoordinatorNodes

logger = logging.getLogger(__name__)


def create_plant_coordinator_graph() -> StateGraph:
    """
    Build LangGraph workflow for plant selection
    
    Workflow (SEQUENTIAL):
    1. query_available_plants
    2. ml_predict
    3. rule_based_scoring
    4. combine_scores
    5. [Router] should_use_llm?
       - Yes -> llm_reasoning -> final_selection
       - No -> final_selection
    6. update_database
    7. END
    """
    
    # Initialize nodes
    nodes = PlantCoordinatorNodes()
    
    # Create graph
    workflow = StateGraph(PlantSelectionState)
    
    # Add nodes
    workflow.add_node("query_available_plants", nodes.query_available_plants)
    workflow.add_node("ml_predict", nodes.ml_predict)
    workflow.add_node("rule_based_scoring", nodes.rule_based_scoring)
    workflow.add_node("combine_scores", nodes.combine_scores)
    workflow.add_node("llm_reasoning", nodes.llm_reasoning)
    workflow.add_node("final_selection", nodes.final_selection)
    workflow.add_node("update_database", nodes.update_database)
    
    # Define SEQUENTIAL workflow (no parallel execution)
    workflow.set_entry_point("query_available_plants")
    
    # Sequential edges
    workflow.add_edge("query_available_plants", "ml_predict")
    workflow.add_edge("ml_predict", "rule_based_scoring")  # ✅ Run after ML
    workflow.add_edge("rule_based_scoring", "combine_scores")  # ✅ Run after rules
    
    # Conditional routing: use LLM or not?
    workflow.add_conditional_edges(
        "combine_scores",
        nodes.should_use_llm,
        {
            "llm_reasoning": "llm_reasoning",
            "final_selection": "final_selection"
        }
    )
    
    # LLM path
    workflow.add_edge("llm_reasoning", "final_selection")
    
    # Final selection -> database -> end
    workflow.add_edge("final_selection", "update_database")
    workflow.add_edge("update_database", END)
    
    logger.info("✅ LangGraph workflow created (sequential)")
    
    return workflow


def compile_graph(checkpointer: bool = False):
    """
    Compile the graph
    
    Args:
        checkpointer: Enable state persistence (optional)
    """
    workflow = create_plant_coordinator_graph()
    
    if checkpointer:
        from langgraph.checkpoint.sqlite import SqliteSaver
        memory = SqliteSaver.from_conn_string(":memory:")
        app = workflow.compile(checkpointer=memory)
    else:
        app = workflow.compile()
    
    return app
