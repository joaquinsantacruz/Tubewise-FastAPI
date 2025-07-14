#!/usr/bin/env python3
"""
Command line script to run database seeders
Usage: python run_seeders.py
"""
import sys
import os

# Add the src directory to the Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.seeders import run_seeders
from src.logging_config import get_logger

# Get logger for this script
logger = get_logger(__name__)

if __name__ == "__main__":
    try:
        run_seeders()
        logger.info("✅ Seeding completed successfully!")
    except Exception as e:
        logger.error(f"❌ Seeding failed: {e}")
        sys.exit(1)
