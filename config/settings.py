"""
Configuration settings for Plant Coordinator Agent
"""
from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from functools import lru_cache
import os

class Settings(BaseSettings):
    """Application settings with environment variables"""
    
    # ========== Pydantic Configuration ==========
    model_config = ConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore"  # ✅ IMPORTANT: Ignore extra fields from .env
    )
    
    # ========== Database Configuration ==========
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "supply_chain"
    DB_USER: str = "supply_chain_user"
    DB_PASSWORD: str = "123231"
    
    # ========== OpenAI API Configuration ==========
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_TEMPERATURE: float = 0.3
    OPENAI_MAX_TOKENS: int = 2048
    
    # ========== ML Models ==========
    ML_MODEL_DIR: str = "./models"
    USE_ML_PREDICTIONS: bool = True
    ML_CONFIDENCE_THRESHOLD: float = 0.70
    
    # ========== Agent Configuration ==========
    AGENT_NAME: str = "plant_coordinator_hybrid_agent"
    AGENT_VERSION: str = "v3.0"
    
    # ========== LLM Decision Thresholds ==========
    LLM_REASONING_THRESHOLD: float = 0.50
    MIN_SCORE_DIFFERENCE: float = 0.05
    
    # ========== Scoring Weights (Rule-based) ==========
    WEIGHT_CAPACITY: float = 0.30
    WEIGHT_RELIABILITY: float = 0.25
    WEIGHT_COST: float = 0.20
    WEIGHT_AFFINITY: float = 0.15
    WEIGHT_DISTANCE: float = 0.10
    
    # ========== Business Rules ==========
    MAX_UTILIZATION_THRESHOLD: float = 0.95
    MIN_ON_TIME_RATE: float = 0.85
    
    # ========== Logging ==========
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/plant_coordinator.log"


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance"""
    return Settings()
