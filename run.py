"""
Used vs New Car Analysis System - Main Execution Script
"""
import os
import sys
import argparse
import logging
import json
from datetime import datetime

# Logging settings
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/app_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def run_streamlit():
    """Run Streamlit app"""
    logger.info("Starting Streamlit app...")
    os.system("streamlit run ui/streamlit_app.py")

def init_database():
    """Initialize database"""
    logger.info("Initializing database...")
    from database.database_schema import DatabaseManager
    
    db_manager = DatabaseManager()
    db_manager.initialize_with_sample_data()
    logger.info("Database initialization completed!")

def crawl_all_data():
    """Collects data from all sources using the integrated crawler."""
    logger.info("Starting the integrated crawling system...")

    try:
        from crawlers.integrated_crawler_system import IntegratedCrawlerSystem
        from config.config import POPULAR_MODELS

        # Define the basic list of cars to crawl
        car_list = []
        for manufacturer, models in POPULAR_MODELS.items():
            if models:
                # Add one representative model for each manufacturer
                car_list.append({'manufacturer': manufacturer, 'model_name': models[0]})
        
        # Create an instance of the integrated crawler system
        integrated_crawler = IntegratedCrawlerSystem()

        # Run used car data collection
        logger.info("--- Starting used car market price information collection ---")
        logger.warning("This may take some time as data is collected from multiple sites.")
        used_car_results = integrated_crawler.crawl_used_cars(car_list, max_items_per_model=10)
        
        total_used_cars = sum(used_car_results.values())
        logger.info(f"--- Used car market price information collection complete ---: Total {total_used_cars} items")
        for source, count in used_car_results.items():
            logger.info(f"  - {source}: {count} items")

        # Run recall data collection
        response = input("\nDo you want to crawl recall information? (y/n): ").lower()
        if response == 'y':
            logger.info("--- Starting recall information collection ---")
            recall_results = integrated_crawler.crawl_recalls()
            logger.info(f"--- Recall information collection complete ---: Total {recall_results} items")
        
        logger.info("All data collection tasks have been completed.")

    except ImportError as e:
        logger.error(f"Failed to import crawler module: {e}")
        logger.error("Please check the file path and class name.")
    except Exception as e:
        logger.error(f"An unexpected error occurred during crawling: {e}")


def test_connection():
    """Test database connection"""
    logger.info("Testing database connection...")
    try:
        from database.db_helper import db_helper
        with db_helper.get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()
            logger.info(f"SUCCESS: MySQL version: {version[0]}")
        return True
    except Exception as e:
        logger.error(f"ERROR: Database connection failed: {e}")
        logger.error("INFO: MySQL is not installed or .env file configuration is required.")
        logger.error("INFO: Please create .env file referring to .env.example file.")
        return False

def main():
    parser = argparse.ArgumentParser(description='Used vs New Car Analysis System')
    parser.add_argument(
        'command',
        choices=['run', 'init', 'crawl', 'test'],
        help='Command to execute (run: run app, init: init DB, crawl: collect data, test: connection test)'
    )
    args = parser.parse_args()
    
    os.makedirs('logs', exist_ok=True)
    logger.info(f"\n{'='*20} Starting {args.command.upper()} {'='*20}")
    
    if args.command == 'run':
        if test_connection():
            run_streamlit()
        else:
            logger.error("Database connection failed. Please run 'python run.py init' first.")
    elif args.command == 'init':
        init_database()
    elif args.command == 'crawl':
        crawl_all_data()
    elif args.command == 'test':
        if test_connection():
            logger.info("SUCCESS: All tests passed!")
        else:
            logger.error("ERROR: Tests failed!")

if __name__ == "__main__":
    main()