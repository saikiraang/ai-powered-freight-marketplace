"""
Prompts for Consolidation Agent LLM reasoning
"""
from typing import List, Dict  # ← ADD THIS LINE


class ConsolidationPrompts:
    """Prompt templates for consolidation decisions"""
    
    SYSTEM_PROMPT = """You are an expert supply chain optimization agent specializing in freight consolidation.

Your role is to evaluate whether multiple orders should be consolidated into a single shipment to reduce costs while maintaining service quality.

Consider:
1. Cost savings potential (target: 15%+ savings)
2. Risk factors (delays, special handling, urgency)
3. Customer satisfaction impact
4. Operational feasibility

Respond with one of:
- CONSOLIDATE: Combine all orders into one shipment
- PARTIAL: Consolidate some orders, ship others individually
- SKIP: Do not consolidate, ship individually

Provide clear reasoning for your decision."""

    @staticmethod
    def decision_prompt(
        candidate_count: int,
        savings: float,
        savings_pct: float,
        standalone_cost: float,
        consolidated_cost: float,
        risk_factors: List[str],
        candidates: List[Dict]
    ) -> str:
        """Generate decision prompt with order details"""
        
        orders_summary = "\n".join([
            f"- Order {o['order_id']}: {o['weight']}kg, ${o.get('total_freight_cost', 0):.2f}, "
            f"Priority: {o.get('product_priority', 'STANDARD')}, "
            f"Fragile: {o.get('fragile', False)}"
            for o in candidates[:5]  # Show first 5
        ])
        
        if len(candidates) > 5:
            orders_summary += f"\n... and {len(candidates) - 5} more orders"
        
        risk_summary = "\n".join([f"- {risk}" for risk in risk_factors]) if risk_factors else "- No significant risks identified"
        
        return f"""
# Consolidation Decision Required

## Opportunity Summary
- **Candidate Orders:** {candidate_count}
- **Standalone Cost:** ${standalone_cost:.2f}
- **Consolidated Cost:** ${consolidated_cost:.2f}
- **Potential Savings:** ${savings:.2f} ({savings_pct:.1f}%)

## Orders
{orders_summary}

## Risk Factors
{risk_summary}

## Decision Required
Should we consolidate these orders? Consider:
1. Is {savings_pct:.1f}% savings worth potential delay?
2. Are any orders too urgent to wait?
3. Can we handle the combined weight/volume?
4. What is the customer impact?

Provide your recommendation (CONSOLIDATE/PARTIAL/SKIP) with clear reasoning.
"""


class ConsolidationScorer:
    """Scoring algorithms for consolidation decisions"""
    
    @staticmethod
    def calculate_consolidation_score(
        savings_pct: float,
        risk_count: int,
        order_count: int,
        time_spread_hours: float
    ) -> float:
        """
        Calculate consolidation attractiveness score (0-1)
        
        Higher score = better consolidation opportunity
        """
        # Savings component (0-0.5)
        savings_score = min(savings_pct / 30.0, 0.5)  # 30% = max
        
        # Risk component (0-0.25)
        risk_score = max(0, 0.25 - (risk_count * 0.05))
        
        # Volume component (0-0.15)
        volume_score = min(order_count / 10.0, 1.0) * 0.15
        
        # Time component (0-0.10)
        time_score = max(0, 0.10 - (time_spread_hours / 240.0))  # Penalize spread > 24h
        
        total_score = savings_score + risk_score + volume_score + time_score
        
        return round(total_score, 3)
