"""
Quick script to check database status
"""
from sqlmodel import Session, select, text
from src.db import engine
from src.logging_config import get_logger
import src.models

# Get logger for this script
logger = get_logger(__name__)

def check_database_status():
    with Session(engine) as session:
        # Check each table
        tables = [
            ("project_statuses", "SELECT id, name FROM project_statuses ORDER BY id"),
            ("priorities", "SELECT id, name FROM priorities ORDER BY id"),
            ("roles", "SELECT id, name FROM roles ORDER BY id"),
            ("idea_states", "SELECT id, name FROM idea_states ORDER BY id"),
            ("task_statuses", "SELECT id, name FROM task_statuses ORDER BY id")
        ]
        
        for table_name, query in tables:
            logger.info(f"\n=== {table_name.upper()} ===")
            try:
                result = session.exec(text(query)).all()
                if result:
                    for row in result:
                        logger.info(f"ID: {row[0]}, Name: {row[1]}")
                else:
                    logger.info("No data found")
            except Exception as e:
                logger.error(f"Error querying {table_name}: {e}")

if __name__ == "__main__":
    check_database_status()
