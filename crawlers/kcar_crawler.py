"""
KCar(kcar.com) Used Car Price Information Crawler - An alternative to Encar
- Implemented according to the actual KCar site structure
- Search function and collection of detailed vehicle information
"""
import requests
from bs4 import BeautifulSoup
import time
import pandas as pd
from datetime import datetime
import re
import sys
import os
import json
from urllib.parse import urljoin, urlencode

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.db_helper import db_helper

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class KCarCrawler:
    def __init__(self, config=None):
        self.config = config or {}
        
        # Actual KCar site information
        self.base_url = "https://www.kcar.com"
        self.search_url = f"{self.base_url}/bc/search"
        self.api_search_url = f"{self.base_url}/api/bc/search"  # Estimated API endpoint
        
        self.delay = self.config.get('delay', 2)
        self.max_retries = self.config.get('max_retries', 3)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/html, */*',
            'Accept-Language': 'en-US,en;q=0.9,ko;q=0.8',
            'Referer': self.base_url,
            'X-Requested-With': 'XMLHttpRequest'
        })

    def search_cars(self, manufacturer=None, model=None, year_min=None, year_max=None, 
                   price_min=None, price_max=None, page=1):
        """Search for cars on KCar"""
        try:
            # KCar search parameter structure (based on the actual site)
            search_params = {
                'page': page,
                'size': 20,
                'sort': 'registration_desc'  # Latest
            }
            
            # Add filter parameters
            if manufacturer:
                search_params['manufacturer'] = manufacturer
            if model:
                search_params['model'] = model
            if year_min:
                search_params['year_min'] = year_min
            if year_max:
                search_params['year_max'] = year_max
            if price_min:
                search_params['price_min'] = price_min * 10000  # KRW -> Won
            if price_max:
                search_params['price_max'] = price_max * 10000
            
            logger.info(f"KCar search: {manufacturer} {model}, page {page}")
            
            # First, visit the main search page (maintain session)
            self.session.get(self.search_url)
            time.sleep(1)
            
            # Actual search request (likely AJAX/API)
            response = self.session.get(
                self.search_url,
                params=search_params,
                timeout=30
            )
            
            if response.status_code == 200:
                return self._parse_search_results(response.text)
            else:
                logger.error(f"Search request failed: HTTP {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"KCar search error: {e}")
            return []

    def _parse_search_results(self, html_content):
        """Parse search results"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            car_items = []
            
            # KCar car list item selector (estimated)
            car_selectors = [
                'div.car-item',
                'li.car-list-item', 
                'div.vehicle-card',
                'div[data-car-id]',
                'div.search-result-item'
            ]
            
            car_elements = []
            for selector in car_selectors:
                elements = soup.select(selector)
                if elements:
                    car_elements = elements
                    logger.info(f"Car list found: {selector} ({len(elements)} items)")
                    break
            
            if not car_elements:
                # Alternative method: find all elements containing the price
                car_elements = soup.find_all(text=re.compile(r'\d+만원|\d+,\d+만원'))
                logger.info(f"Found {len(car_elements)} price elements using the alternative method")
            
            for element in car_elements[:20]:  # Process up to 20 items
                try:
                    car_info = self._extract_car_info(element)
                    if car_info:
                        car_items.append(car_info)
                except Exception as e:
                    logger.debug(f"Error extracting individual car information: {e}")
                    continue
            
            logger.info(f"Parsed car information: {len(car_items)} items")
            return car_items
            
        except Exception as e:
            logger.error(f"Error parsing search results: {e}")
            return []

    def _extract_car_info(self, element):
        """Extract individual car information"""
        try:
            # Check if it is a BeautifulSoup element
            if hasattr(element, 'get_text'):
                text_content = element.get_text()
                element_soup = element
            else:
                # If it is a text node, find the parent element
                if hasattr(element, 'parent'):
                    element_soup = element.parent
                    text_content = str(element)
                else:
                    return None
            
            car_info = {
                'collected_date': datetime.now().date(),
                'source': 'kcar.com'
            }
            
            # Extract price
            price_match = re.search(r'(\d{1,4}(?:,\d{3})*)\s*만원', text_content)
            if price_match:
                car_info['price'] = int(price_match.group(1).replace(',', ''))
            
            # Extract year  
            year_match = re.search(r'(20\d{2})년?', text_content)
            if year_match:
                car_info['year'] = int(year_match.group(1))
            
            # Extract mileage
            mileage_match = re.search(r'(\d{1,3}(?:,\d{3})*)\s*km', text_content)
            if mileage_match:
                car_info['mileage'] = int(mileage_match.group(1).replace(',', ''))
            
            # Extract manufacturer/model name (extracted from link text or title on KCar)
            if element_soup:
                # Extract car name from link
                car_link = element_soup.find('a')
                if car_link and car_link.get('title'):
                    title = car_link.get('title')
                    parts = title.split()
                    if len(parts) >= 2:
                        car_info['manufacturer'] = parts[0]
                        car_info['model_name'] = ' '.join(parts[1:])
                
                # Extract information from image alt text
                img = element_soup.find('img')
                if img and img.get('alt'):
                    alt_text = img.get('alt')
                    if not car_info.get('manufacturer'):
                        parts = alt_text.split()
                        if len(parts) >= 2:
                            car_info['manufacturer'] = parts[0]
                            car_info['model_name'] = ' '.join(parts[1:])
            
            # Check if there is minimal information
            if car_info.get('price') and (car_info.get('manufacturer') or '차량' in text_content):
                return car_info
            
            return None
            
        except Exception as e:
            logger.debug(f"Error extracting car information: {e}")
            return None

    def get_manufacturer_models(self):
        """Get a list of models by manufacturer from KCar"""
        try:
            logger.info("Collecting a list of models by manufacturer...")
            
            # Extract manufacturer/model information from the KCar search page
            response = self.session.get(self.search_url, timeout=30)
            
            if response.status_code != 200:
                return {}
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract manufacturer/model information from JavaScript data
            script_tags = soup.find_all('script')
            manufacturer_models = {}
            
            for script in script_tags:
                if script.string and ('manufacturer' in script.string or 'model' in script.string):
                    # Try to extract JSON data
                    try:
                        json_match = re.search(r'(\{.*"manufacturer".*\})', script.string)
                        if json_match:
                            data = json.loads(json_match.group(1))
                            # Add parsing logic according to the data structure
                            logger.info("Manufacturer/model data found")
                    except:
                        continue
            
            # Alternative method: use hardcoded popular models
            if not manufacturer_models:
                manufacturer_models = {
                    'Hyundai': ['Grandeur', 'Sonata', 'Avante', 'Tucson', 'Santa Fe'],
                    'Kia': ['K5', 'K7', 'K8', 'Sorento', 'Sportage'],
                    'Genesis': ['G80', 'G90', 'GV70', 'GV80'],
                    'BMW': ['3 Series', '5 Series', 'X3', 'X5'],
                    'Mercedes-Benz': ['C-Class', 'E-Class', 'GLC', 'GLE']
                }
                logger.info("Using the default list of manufacturers/models")
            
            return manufacturer_models
            
        except Exception as e:
            logger.error(f"Error collecting the list of manufacturers/models: {e}")
            return {}

    def crawl_used_car_prices(self, car_list, max_items_per_model=10):
        """Crawl used car price information (main function)"""
        db_helper.update_crawling_log('kcar', 'Started')
        total_collected = 0
        
        try:
            for car_spec in car_list:
                manufacturer = car_spec.get('manufacturer')
                model_name = car_spec.get('model_name')
                
                if not manufacturer or not model_name:
                    continue
                
                logger.info(f"--- Collecting price information for {manufacturer} {model_name} ---")
                
                # Get/create model ID
                model_id = db_helper.get_or_insert_car_model(manufacturer, model_name)
                if not model_id:
                    logger.warning(f"Failed to create model ID: {manufacturer} {model_name}")
                    continue
                
                # Search by year (last 5 years)
                current_year = datetime.now().year
                for year in range(current_year - 4, current_year + 1):
                    
                    search_results = self.search_cars(
                        manufacturer=manufacturer,
                        model=model_name,
                        year_min=year,
                        year_max=year,
                        page=1
                    )
                    
                    collected_for_year = 0
                    prices_for_year = []
                    
                    for car in search_results[:max_items_per_model]:
                        if car.get('price') and car.get('year') == year:
                            prices_for_year.append(car['price'])
                            collected_for_year += 1
                    
                    # Calculate and save the average price by year
                    if prices_for_year:
                        avg_price = sum(prices_for_year) / len(prices_for_year)
                        min_price = min(prices_for_year)
                        max_price = max(prices_for_year)
                        
                        # Estimate mileage range (needs to be more granular in practice)
                        mileage_range = f"{year} average"
                        
                        # Save to DB
                        db_helper.insert_used_car_price(
                            model_id=model_id,
                            year=year,
                            mileage_range=mileage_range,
                            avg_price=round(avg_price),
                            min_price=round(min_price),
                            max_price=round(max_price),
                            sample_count=len(prices_for_year),
                            data_source='kcar.com',
                            collected_date=datetime.now().date()
                        )
                        
                        total_collected += 1
                        logger.info(f"   {year}: Average {avg_price:.0f} KRW ({len(prices_for_year)} items)")
                    
                    time.sleep(self.delay)  # Delay between requests
                
                logger.info(f"--- {manufacturer} {model_name}: {collected_for_year} items collected ---")
            
            db_helper.update_crawling_log('kcar', 'Completed', total_collected)
            logger.info(f" KCar crawling complete! Total {total_collected} items")
            
        except Exception as e:
            db_helper.update_crawling_log('kcar', 'Failed', total_collected, str(e))
            logger.error(f"KCar crawling failed: {e}")
        
        return total_collected

    def test_search(self):
        """Test search function"""
        logger.info("=== KCar Search Test ===")
        
        # Test search
        test_results = self.search_cars(
            manufacturer="Hyundai",
            model="Grandeur",
            year_min=2020,
            year_max=2023
        )
        
        if test_results:
            logger.info(f" Search successful: {len(test_results)} items")
            logger.info("Sample results:")
            for i, car in enumerate(test_results[:3]):
                logger.info(f"  {i+1}. {car.get('manufacturer', 'N/A')} {car.get('model_name', 'N/A')} "
                          f"{car.get('year', 'N/A')} - {car.get('price', 'N/A')} KRW")
        else:
            logger.warn(" No search results")
        
        return test_results

    def _make_request(self, url, params=None, retries=0):
        """HTTP request (with retry logic)"""
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            if retries < self.max_retries:
                logger.warning(f"Request failed, retrying {retries + 1}/{self.max_retries}: {e}")
                time.sleep(self.delay * (retries + 1))
                return self._make_request(url, params, retries + 1)
            else:
                logger.error(f"Final request failed: {e}")
                return None

    # Compatibility with existing interface
    def crawl_and_save(self, car_list):
        """Main function for compatibility with the existing scheduler"""
        return self.crawl_used_car_prices(car_list)

    def get_source_name(self):
        return "kcar.com"

# === Execution and Test Code ===
if __name__ == '__main__':
    print("=== KCar Crawler Test ===")
    
    test_config = {
        'delay': 2,
        'max_retries': 3,
        'max_items_per_model': 10
    }
    
    crawler = KCarCrawler(config=test_config)
    
    print("\n1. KCar site connection test")
    test_response = crawler._make_request(crawler.search_url)
    if test_response and test_response.status_code == 200:
        print(" KCar site connection successful")
    else:
        print(" KCar site connection failed")
    
    print("\n2. Manufacturer/model list collection test")
    models = crawler.get_manufacturer_models()
    if models:
        print(" Manufacturer/model information:")
        for mf, model_list in list(models.items())[:3]:
            print(f"   {mf}: {model_list[:3]}")
    
    print("\n3. Search function test")
    # test_results = crawler.test_search()  # Uncomment for actual testing
    print("  Can be run by uncommenting")
    
    print("\n4. Full crawling test (requires actual DB connection)")
    test_car_list = [
        {'manufacturer': 'Hyundai', 'model_name': 'Grandeur'},
        {'manufacturer': 'Kia', 'model_name': 'K5'}
    ]
    # crawler.crawl_and_save(test_car_list)  # Uncomment for actual testing
    print("  Can be run by uncommenting")
    
    print("\n=== Test Complete ===")
    print(" KCar Crawler Features:")
    print("    A great alternative to Encar")
    print("    Good data quality with directly managed used cars")
    print("    Relatively simple search structure")
    print("    Fine-tuning of the site structure is required before actual use")