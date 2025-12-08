"""
OpenAI API client for complex reasoning
"""
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
import json
import logging
from typing import Dict, Any, List
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class OpenAIClient:
    """OpenAI LLM client with retry logic"""
    
    def __init__(self):
        """Initialize OpenAI API"""
        
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=settings.OPENAI_TEMPERATURE,
            max_tokens=settings.OPENAI_MAX_TOKENS,
            api_key=settings.OPENAI_API_KEY,
            model_kwargs={
                "response_format": {"type": "json_object"}  # Force JSON output
            }
        )
        
        logger.info(f"✅ OpenAI {settings.OPENAI_MODEL} initialized")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    def select_best_plant(self, candidates: List[Dict[str, Any]], 
                         order_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use OpenAI to select best plant when scores are close
        
        Args:
            candidates: List of top candidate plants with scores
            order_context: Order details
        
        Returns:
            {
                "selected_plant": "PLANT16",
                "confidence": 0.87,
                "reasoning": "Selected PLANT16 because...",
                "risk_factors": ["capacity", "weather"]
            }
        """
        
        system_prompt = """You are an expert supply chain coordinator. 
Analyze candidate plants and select the best one for the order.
Always respond with valid JSON only."""

        user_prompt = self._build_selection_prompt(candidates, order_context)
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        try:
            response = self.llm.invoke(messages)
            result = json.loads(response.content)
            
            logger.info(f"✅ OpenAI selected: {result.get('selected_plant')}")
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse OpenAI response: {e}")
            logger.error(f"Raw response: {response.content}")
            
            # Fallback: return first candidate
            return {
                "selected_plant": candidates[0]['plant_code'],
                "confidence": 0.60,
                "reasoning": "LLM parsing failed, selected by highest score",
                "risk_factors": ["llm_error"]
            }
        
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise
    
    def _build_selection_prompt(self, candidates: List[Dict[str, Any]], 
                                order_context: Dict[str, Any]) -> str:
        """Build structured prompt for plant selection"""
        
        return f"""
Analyze these candidate plants and select the best one for the order.

## Order Context
{json.dumps(order_context, indent=2)}

## Candidate Plants (sorted by score)
{json.dumps(candidates[:3], indent=2)}

## Selection Criteria (Priority Order)
1. **Capacity Availability**: Avoid plants >90% utilized
2. **Reliability**: Prefer plants with >90% on-time delivery
3. **Cost Efficiency**: Balance cost vs quality
4. **Customer History**: Consider customer-plant affinity
5. **Transit Time**: Minimize delivery time

## Decision Rules
- Never select plants at OVERLOAD capacity status
- For urgent orders (service_level=DTD), prioritize speed over cost
- For high-value customers, prioritize reliability
- If scores are within 0.03 difference, choose based on customer preference
- If ML confidence is high (>0.8), trust ML recommendation

## Required Output (JSON only)
Respond with this exact JSON structure:
{{
    "selected_plant": "PLANT_CODE",
    "confidence": 0.85,
    "reasoning": "Brief 2-3 sentence explanation",
    "key_factors": ["factor1", "factor2", "factor3"],
    "risk_assessment": "LOW"
}}

Provide ONLY the JSON response, no other text.
"""


# Global OpenAI client instance
openai_client = OpenAIClient()
