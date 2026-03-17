"""
Logging utility

Helps track system events and errors.
"""
import logging

# Configure logging format and level
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# Create logger instance
logger = logging.getLogger(__name__)

# Export logger
__all__ = ['logger']