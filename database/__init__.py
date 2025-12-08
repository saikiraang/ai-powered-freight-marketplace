
"""
Database Package
Database connection, queries, and utilities
"""

# Import the database instance (not the class)
from .connection import db

# Import query classes
from .queries import PlantQueries, CarrierQueries, ConsolidationQueries

__all__ = [
    
    'PlantQueries',
    'CarrierQueries',
    'ConsolidationQueries',
]
