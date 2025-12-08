"""
Configuration Package
Application settings and environment variables
"""

# Import only what exists in settings.py
try:
    from .settings import (
        ANTHROPIC_API_KEY,
        DATABASE_URL,
    )
except ImportError:
    pass

# Try to import OpenAI settings if they exist
try:
    from .settings import OPENAI_API_KEY, OPENAI_MODEL
except ImportError:
    OPENAI_API_KEY = None
    OPENAI_MODEL = "gpt-4o"

# Try to import Anthropic model if it exists
try:
    from .settings import ANTHROPIC_MODEL
except ImportError:
    ANTHROPIC_MODEL = "claude-3-5-sonnet-20241022"

__all__ = [
    'OPENAI_API_KEY',
    'ANTHROPIC_API_KEY',
    'DATABASE_URL',
    'OPENAI_MODEL',
    'ANTHROPIC_MODEL',
]
