from langgraph.graph import StateGraph, END
import logging

from agents.carrier_selection.state import CarrierSelectionState
from agents.carrier_selection.nodes import CarrierSelectionNodes

logger = logging.getLogger(__name__)


def create_carrier_graph() -> StateGraph:
    nodes = CarrierSelectionNodes()
    g = StateGraph(CarrierSelectionState)

    g.add_node("query_candidate_rates", nodes.query_candidate_rates)
    g.add_node("ml_predict", nodes.ml_predict)
    g.add_node("rule_based_scoring", nodes.rule_based_scoring)
    g.add_node("combine_scores", nodes.combine_scores)
    g.add_node("llm_reasoning", nodes.llm_reasoning)
    g.add_node("final_selection", nodes.final_selection)
    g.add_node("update_database", nodes.update_database)

    g.set_entry_point("query_candidate_rates")
    g.add_edge("query_candidate_rates", "ml_predict")
    g.add_edge("ml_predict", "rule_based_scoring")
    g.add_edge("rule_based_scoring", "combine_scores")

    g.add_conditional_edges(
        "combine_scores",
        nodes.should_use_llm,
        {"llm_reasoning": "llm_reasoning", "final_selection": "final_selection"},
    )
    g.add_edge("llm_reasoning", "final_selection")
    g.add_edge("final_selection", "update_database")
    g.add_edge("update_database", END)

    return g


def compile_graph(checkpointer: bool = False):
    g = create_carrier_graph()
    if checkpointer:
        from langgraph.checkpoint.sqlite import SqliteSaver
        mem = SqliteSaver.from_conn_string(":memory:")
        return g.compile(checkpointer=mem)
    return g.compile()
