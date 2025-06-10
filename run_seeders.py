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

if __name__ == "__main__":
    try:
        run_seeders()
        print("\n✅ Seeding completed successfully!")
    except Exception as e:
        print(f"\n❌ Seeding failed: {e}")
        sys.exit(1)
