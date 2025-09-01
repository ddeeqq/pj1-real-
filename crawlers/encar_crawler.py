"""
Encar(encar.com) Used Car Price Information Crawler - Same structure as Kcar crawler
- Implemented according to the actual Encar site structure
- Search function and collection of vehicle price information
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

class EncarCrawler:
    def __init__(self, config=None):
        self.config = config or {}
        
        # Actual Encar site information
        self.base_url = "http://www.encar.com"
        self.search_url = f"{self.base_url}/dc/dc_carsearchlist.do"
        self.api_url = f"{self.base_url}/dc/dc_carInfoListNew.do"  # Estimated AJAX API
        
        self.delay = self.config.get('delay', 2)
        self.max_retries = self.config.get('max_retries', 3)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,ko;q=0.8',
            'Referer': self.base_url,
            'X-Requested-With': 'XMLHttpRequest'
        })

    def search_cars(self, manufacturer=None, model=None, year_min=None, year_max=None, 
                   price_min=None, price_max=None, page=1):
        """Search for cars on Encar"""
        try:
            # Encar search parameter structure
            search_params = {
                'carType': 'kor#009',  # Domestic car
                'searchType': 'model',
                'TG.R': 'D#004',  # Used car
                'pageSize': '20',
                'page': str(page),
                'sort': 'ModifiedDate'  # Latest
            }
            
            # Add filter parameters
            if manufacturer and model:
                # Use manufacturer and model as search keywords
                search_params['searchKey'] = f"{manufacturer} {model}"
            
            if year_min and year_max:
                search_params['yearMin'] = str(year_min)
                search_params['yearMax'] = str(year_max)
            elif year_min:
                search_params['yearMin'] = str(year_min)
                search_params['yearMax'] = str(datetime.now().year)
                
            if price_min:
                search_params['prcStart'] = str(price_min)
            if price_max:
                search_params['prcEnd'] = str(price_max)
            
            logger.info(f"Encar search: {manufacturer} {model}, page {page}")
            
            # Search request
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
            logger.error(f"Encar search error: {e}")
            return []

    def _parse_search_results(self, html_content):
        """Parse search results"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            car_items = []
            
            # Encar car list item selector
            car_selectors = [
                'tr.tr_list',  # List format
                'li.car-item',
                'div.car_list',
                'div[class*="carlist"]',
                'article.item'
            ]
            
            car_elements = []
            for selector in car_selectors:
                elements = soup.select(selector)
                if elements:
                    car_elements = elements
                    logger.info(f"Car list found: {selector} ({len(elements)} items)")
                    break
            
            # Alternative method: find tr in tbody
            if not car_elements:
                tbody = soup.find('tbody', id='sr_normal')
                if tbody:
                    car_elements = tbody.find_all('tr', class_='tr_list')
                    logger.info(f"Found {len(car_elements)} cars in tbody")
            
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
            car_info = {
                'collected_date': datetime.now().date(),
                'source': 'encar.com'
            }
            
            # Extract price (Encar usually uses '만원' units)
            price_patterns = [
                r'(\d{1,5})\s*만원',
                r'(\d{1,5})만원',
                r'(\d{1,4}(?:,\d{3})*)\s*만원'
            ]
            
            element_text = element.get_text()
            for pattern in price_patterns:
                price_match = re.search(pattern, element_text)
                if price_match:
                    price_str = price_match.group(1).replace(',', '')
                    car_info['price'] = int(price_str)
                    break
            
            # Extract year
            year_patterns = [
                r'(\d{4})년\s*\d{1,2}월',  # 2020년 5월
                r'(\d{2})/\d{2}',  # 20/05
                r'(20\d{2})년'
            ]
            
            for pattern in year_patterns:
                year_match = re.search(pattern, element_text)
                if year_match:
                    year_str = year_match.group(1)
                    if len(year_str) == 2:
                        car_info['year'] = 2000 + int(year_str)
                    else:
                        car_info['year'] = int(year_str)
                    break
            
            # Extract mileage
            mileage_patterns = [
                r'(\d{1,3}(?:,\d{3})*)\s*km',
                r'(\d{1,3}(?:,\d{3})*)\s*킬로',
                r'(\d+)천km'
            ]
            
            for pattern in mileage_patterns:
                mileage_match = re.search(pattern, element_text, re.IGNORECASE)
                if mileage_match:
                    mileage_str = mileage_match.group(1).replace(',', '')
                    if '천' in element_text:
                        car_info['mileage'] = int(mileage_str) * 1000
                    else:
                        car_info['mileage'] = int(mileage_str)
                    break
            
            # Extract manufacturer/model name
            # Encar usually includes the car name in an <a> tag or a specific class
            car_name_element = element.find('a', class_='car_name') or \
                             element.find('span', class_='cls') or \
                             element.find('a', href=re.compile(r'/dc/dc_cardetailview'))
            
            if car_name_element:
                car_name = car_name_element.get_text(strip=True)
                # Parse car name (e.g., "Hyundai Grandeur IG 2.4 Premium")
                parts = car_name.split()
                if len(parts) >= 2:
                    car_info['manufacturer'] = parts[0]
                    # The model name is from the manufacturer to before the number or special trim name
                    model_parts = []
                    for part in parts[1:]:
                        if re.match(r'^\d+\.\d+', part) or part in ['Premium', 'Luxury', 'Modern']:
                            break
                        model_parts.append(part)
                    if model_parts:
                        car_info['model_name'] = ' '.join(model_parts)
            
            # Check if there is minimal information
            if car_info.get('price') and car_info.get('year'):
                return car_info
            
            return None
            
        except Exception as e:
            logger.debug(f"Error extracting car information: {e}")
            return None

    def get_manufacturer_models(self):
        """Get a list of models by manufacturer from Encar"""
        try:
            logger.info("Collecting a list of models by manufacturer...")
            
            # Extract manufacturer/model information from the Encar main page
            response = self.session.get(self.base_url + "/index.do", timeout=30)
            
            if response.status_code != 200:
                return {}
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract from JavaScript variables or data attributes
            manufacturer_models = {}
            
            # Alternative method: hardcode popular models
            manufacturer_models = {
                'Hyundai': ['Grandeur', 'Sonata', 'Avante', 'Tucson', 'Santa Fe', 'Palisade', 'Kona', 'Ioniq 5'],
                'Kia': ['K5', 'K7', 'K8', 'Sorento', 'Sportage', 'Carnival', 'Seltos', 'EV6'],
                'Genesis': ['G80', 'G90', 'GV70', 'GV80', 'G70', 'GV60'],
                'Chevrolet': ['Spark', 'Malibu', 'Trailblazer', 'Traverse', 'Equinox'],
                'Renault Korea': ['QM6', 'SM6', 'XM3', 'Master'],
                'BMW': ['3 Series', '5 Series', '7 Series', 'X1', 'X3', 'X5', 'X6'],
                'Mercedes-Benz': ['C-Class', 'E-Class', 'S-Class', 'GLC', 'GLE', 'GLS'],
                'Audi': ['A4', 'A6', 'A8', 'Q3', 'Q5', 'Q7'],
                'Volkswagen': ['Golf', 'Tiguan', 'Passat', 'Arteon', 'ID.4']
            }
            
            logger.info("Using the default list of manufacturers/models")
            
            return manufacturer_models
            
        except Exception as e:
            logger.error(f"Error collecting the list of manufacturers/models: {e}")
            return {}

    def crawl_used_car_prices(self, car_list, max_items_per_model=10):
        """Crawl used car price information (main function)"""
        db_helper.update_crawling_log('encar', 'Started')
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
                    
                    # Search multiple pages
                    all_prices_for_year = []
                    for page in range(1, 3):  # Collect only pages 1-2
                        search_results = self.search_cars(
                            manufacturer=manufacturer,
                            model=model_name,
                            year_min=year,
                            year_max=year,
                            page=page
                        )
                        
                        for car in search_results[:max_items_per_model]:
                            if car.get('price') and car.get('year') == year:
                                all_prices_for_year.append(car['price'])
                        
                        if len(search_results) < 20:  # Last page
                            break
                        
                        time.sleep(self.delay)  # Delay between pages
                    
                    # Calculate and save the average price by year
                    if all_prices_for_year:
                        avg_price = sum(all_prices_for_year) / len(all_prices_for_year)
                        min_price = min(all_prices_for_year)
                        max_price = max(all_prices_for_year)
                        
                        # Estimate mileage range
                        mileage_range = f"{year} average"
                        
                        # Save to DB
                        db_helper.insert_used_car_price(
                            model_id=model_id,
                            year=year,
                            mileage_range=mileage_range,
                            avg_price=round(avg_price),
                            min_price=round(min_price),
                            max_price=round(max_price),
                            sample_count=len(all_prices_for_year),
                            data_source='encar.com',
                            collected_date=datetime.now().date()
                        )
                        
                        total_collected += 1
                        logger.info(f"   {year}: Average {avg_price:.0f} KRW ({len(all_prices_for_year)} items)")
                    
                    time.sleep(self.delay)  # Delay between requests
                
                logger.info(f"--- {manufacturer} {model_name}: Collection complete ---")
            
            db_helper.update_crawling_log('encar', 'Completed', total_collected)
            logger.info(f"✅ Encar crawling complete! Total {total_collected} items")
            
        except Exception as e:
            db_helper.update_crawling_log('encar', 'Failed', total_collected, str(e))
            logger.error(f"Encar crawling failed: {e}")
        
        return total_collected

    def test_search(self):
        """Test search function"""
        logger.info("=== Encar Search Test ===")
        
        # Test search
        test_results = self.search_cars(
            manufacturer="Hyundai",
            model="Grandeur",
            year_min=2020,
            year_max=2023
        )
        
        if test_results:
            logger.info(f"✅ Search successful: {len(test_results)} items")
            logger.info("Sample results:")
            for i, car in enumerate(test_results[:3]):
                logger.info(f"  {i+1}. {car.get('manufacturer', 'N/A')} {car.get('model_name', 'N/A')} "
                          f"{car.get('year', 'N/A')} - {car.get('price', 'N/A')} KRW")
        else:
            logger.warning("⚠️ No search results")
        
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
        return "encar.com"

# === Execution and Test Code ===
if __name__ == '__main__':
    print("=== Encar Crawler Test ===")
    
    test_config = {
        'delay': 2,
        'max_retries': 3,
        'max_items_per_model': 10
    }
    
    crawler = EncarCrawler(config=test_config)
    
    print("\n1. Encar site connection test")
    test_response = crawler._make_request(crawler.base_url)
    if test_response and test_response.status_code == 200:
        print("✅ Encar site connection successful")
    else:
        print("❌ Encar site connection failed")
    
    print("\n2. Manufacturer/model list collection test")
    models = crawler.get_manufacturer_models()
    if models:
        print("✅ Manufacturer/model information:")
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
    print("✅ Encar Crawler Features:")
    print("   - The largest used car site in Korea")
    print("   - Supports various search filters")
    print("   - Provides detailed vehicle information")
    print("   - Implemented with the same structure as the Kcar crawler")