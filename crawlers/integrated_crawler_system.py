import sys
import os
import logging
import time
from datetime import datetime
import json

# Project path settings
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from kcar_crawler import KCarCrawler
from encar_crawler import EncarCrawler
from kbchachacha_crawler import KBChachachaCrawler
from recall_crawler import RecallCrawler

# Logging settings
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/crawler_integrated_{datetime.now().strftime("%Y%m%d_%H%M")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class IntegratedCrawlerSystem:
    def __init__(self, config=None):
        self.config = config or self._load_config()
        self.used_car_crawlers = {}
        self.recall_crawler = None
        
        self._initialize_crawlers()

    def _load_config(self):
        """Load configuration file"""
        try:
            config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'scheduler_config.json')
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f).get('crawling', {})
        except Exception as e:
            logger.error(f"❌ Failed to load configuration file: {e}")
            return {}

    def _initialize_crawlers(self):
        """Initialize crawler instances"""
        crawler_map = {
            'kcar': KCarCrawler,
            'encar': EncarCrawler,
            'kb': KBChachachaCrawler
        }
        for name, crawler_class in crawler_map.items():
            if self.config.get(name, {}).get('enabled', True):
                self.used_car_crawlers[name] = crawler_class(self.config.get(name, {}))
                logger.info(f"✅ {name} crawler initialized successfully")

        if self.config.get('recall', {}).get('enabled', True):
            self.recall_crawler = RecallCrawler(self.config.get('recall', {}))
            logger.info("✅ Recall crawler initialized successfully")

    def crawl_used_cars(self, car_list, max_items_per_model=10):
        """Collect data from all used car sources"""
        results = {}
        for name, instance in self.used_car_crawlers.items():
            logger.info(f"--- Starting {name.upper()} used car data collection ---")
            try:
                collected_count = instance.crawl_and_save(car_list, max_items_per_model)
                results[name] = collected_count
                logger.info(f"--- {name.upper()} collection complete: {collected_count} items ---")
            except Exception as e:
                logger.error(f"[ERROR] {name} crawling failed: {e}")
                results[name] = 0
            time.sleep(2) # Courtesy between sites
        return results

    def crawl_recalls(self, days=30, max_pages=5):
        """Collect recall information"""
        if not self.recall_crawler:
            logger.warning("Recall crawler is disabled.")
            return 0
        try:
            return self.recall_crawler.crawl_recent_recalls(days, max_pages)
        except Exception as e:
            logger.error(f"[ERROR] Recall crawling failed: {e}")
            return 0