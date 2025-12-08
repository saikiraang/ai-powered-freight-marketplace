"""
Google Gemini API client for complex reasoning
"""
import google.generativeai as genai
import json
import logging
from typing import Dict, Any, List
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class GeminiClient:
    """Gemini LLM client with retry logic"""
    
    def __init__(self):
        """Initialize Gemini API"""
        genai.configure(api_key=settings.GEMINI_API_KEY)
        
        self.model = genai.GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            generation_config={
                "temperature": settings.GEMINI_TEMPERATURE,
                "max_output_tokens": settings.GEMINI_MAX_TOKENS,
                "response_mime_type": "application/json"
            }
        )
        
        logger.info(f"✅ Gemini {settings.GEMINI_MODEL} initialized")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    def select_best_plant(self, candidates: List[Dict[str, Any]], 
                         order_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use Gemini to select best plant when scores are close
        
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
        
        prompt = self._build_selection_prompt(candidates, order_context)
        
        try:
            response = self.model.generate_content(prompt)
            result = json.loads(response.text)
            
            logger.info(f"✅ Gemini selected: {result.get('selected_plant')}")
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response: {e}")
            logger.error(f"Raw response: {response.text}")
            
            # Fallback: return first candidate
            return {
                "selected_plant": candidates[0]['plant_code'],
                "confidence": 0.60,
                "reasoning": "LLM parsing failed, selected by highest score",
                "risk_factors": ["llm_error"]
            }
        
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise
    
    def _build_selection_prompt(self, candidates: List[Dict[str, Any]], 
                                order_context: Dict[str, Any]) -> str:
        """Build structured prompt for plant selection"""
        
        return f"""
You are an expert supply chain coordinator. Analyze these candidate plants and select the best one.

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

## Required Output (JSON only, no markdown)
{{
    "selected_plant": "PLANT_CODE",
    "confidence": 0.85,
    "reasoning": "Brief 2-3 sentence explanation",
    "key_factors": ["factor1", "factor2", "factor3"],
    "risk_assessment": "LOW/MEDIUM/HIGH"
}}

Think step-by-step and provide your decision in JSON format.
"""


# Global Gemini client instance
gemini_client = GeminiClient()
