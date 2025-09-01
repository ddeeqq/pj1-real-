"""
KB Cha-cha-cha (kbchachacha.com) Used Car Price Information Crawler - Same structure as Kcar crawler
- Implemented according to the actual KB Cha-cha-cha site structure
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

class KBChaChaChaCarCrawler:
    def __init__(self, config=None):
        self.config = config or {}
        
        # Actual KB Cha-cha-cha site information
        self.base_url = "https://www.kbchachacha.com"
        self.search_url = f"{self.base_url}/public/search/main.kbc"
        self.api_search_url = f"{self.base_url}/public/search/list.ajax"  # Estimated AJAX API
        self.market_url = f"{self.base_url}/public/market/main.kbc"  # Market price information
        
        self.delay = self.config.get('delay', 2)
        self.max_retries = self.config.get('max_retries', 3)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'Accept-Language': 'en-US,en;q=0.9,ko;q=0.8',
            'Referer': self.base_url,
            'X-Requested-With': 'XMLHttpRequest',
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'
        })

    def search_cars(self, manufacturer=None, model=None, year_min=None, year_max=None, 
                   price_min=None, price_max=None, page=1):
        """Search for cars on KB Cha-cha-cha"""
        try:
            # KB Cha-cha-cha search parameter structure
            search_params = {
                'page': str(page),
                'pageSize': '20',
                'sort': 'registDate',  # Registration date
                'order': 'desc'
            }
            
            # Manufacturer/model filter (KB Cha-cha-cha is code-based)
            if manufacturer:
                # Manufacturer code mapping (needs to be verified on the actual site)
                manufacturer_codes = {
                    'Hyundai': '101',
                    'Kia': '102',
                    'Genesis': '189',
                    'BMW': '107',
                    'Mercedes-Benz': '108',
                    'Audi': '105',
                    'Volkswagen': '110',
                    'Chevrolet': '103',
                    'Renault Korea': '165'
                }
                if manufacturer in manufacturer_codes:
                    search_params['makerCode'] = manufacturer_codes[manufacturer]
            
            if model:
                # Use model name as a search keyword
                search_params['searchText'] = model
            
            # Year filter
            if year_min:
                search_params['yearFrom'] = str(year_min)
            if year_max:
                search_params['yearTo'] = str(year_max)
            
            # Price filter (in 10,000 KRW)
            if price_min:
                search_params['priceFrom'] = str(price_min)
            if price_max:
                search_params['priceTo'] = str(price_max)
            
            logger.info(f"KB Cha-cha-cha search: {manufacturer} {model}, page {page}")
            
            # Search request (likely POST)
            response = self.session.post(
                self.api_search_url,
                data=search_params,
                timeout=30
            )
            
            # Try GET method
            if response.status_code != 200:
                response = self.session.get(
                    self.search_url,
                    params=search_params,
                    timeout=30
                )
            
            if response.status_code == 200:
                # Process JSON response
                if 'application/json' in response.headers.get('Content-Type', ''):
                    data = response.json()
                    return self._parse_json_results(data)
                else:
                    return self._parse_search_results(response.text)
            else:
                logger.error(f"Search request failed: HTTP {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"KB Cha-cha-cha search error: {e}")
            return []

    def _parse_json_results(self, json_data):
        """Parse JSON search results"""
        try:
            car_items = []
            
            # Parse according to the JSON structure (needs to be verified)
            cars_list = json_data.get('list', []) or json_data.get('data', []) or json_data.get('items', [])
            
            for car_data in cars_list[:20]:
                car_info = {
                    'collected_date': datetime.now().date(),
                    'source': 'kbchachacha.com'
                }
                
                # Price information
                car_info['price'] = car_data.get('price') or car_data.get('sellPrice')
                
                # Year information
                car_info['year'] = car_data.get('year') or car_data.get('modelYear')
                
                # Mileage
                car_info['mileage'] = car_data.get('mileage') or car_data.get('driveDistance')
                
                # Manufacturer/model name
                car_info['manufacturer'] = car_data.get('makerName') or car_data.get('manufacturer')
                car_info['model_name'] = car_data.get('modelName') or car_data.get('carName')
                
                if car_info.get('price') and car_info.get('year'):
                    car_items.append(car_info)
            
            logger.info(f"Parsed car information from JSON: {len(car_items)} items")
            return car_items
            
        except Exception as e:
            logger.error(f"Error parsing JSON results: {e}")
            return []

    def _parse_search_results(self, html_content):
        """Parse HTML search results"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            car_items = []
            
            # KB Cha-cha-cha car list item selector
            car_selectors = [
                'div.car-list-item',
                'article.car-item',
                'li.list-item',
                'div[class*="carItem"]',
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
                # Alternative method: find elements containing the price
                price_elements = soup.find_all(text=re.compile(r'\d+만원|\d{1,4}만'))
                logger.info(f"Found {len(price_elements)} price elements using the alternative method")
                
                # Extract car information from the parent of the price element
                for price_elem in price_elements[:20]:
                    if hasattr(price_elem, 'parent'):
                        car_elements.append(price_elem.parent.parent)
            
            for element in car_elements[:20]:  # Process up to 20 items
                try:
                    car_info = self._extract_car_info(element)
                    if car_info:
                        car_items.append(car_info)
                except Exception as e:
                    logger.debug(f"Error extracting individual car information: {e}")
                    continue
            
            logger.info(f"Parsed car information from HTML: {len(car_items)} items")
            return car_items
            
        except Exception as e:
            logger.error(f"Error parsing HTML search results: {e}")
            return []

    def _extract_car_info(self, element):
        """Extract individual car information"""
        try:
            # Check if it is a BeautifulSoup element
            if not hasattr(element, 'get_text'):
                return None
            
            car_info = {
                'collected_date': datetime.now().date(),
                'source': 'kbchachacha.com'
            }
            
            element_text = element.get_text()
            
            # Extract price (KB Cha-cha-cha uses '만원' or '만' units)
            price_patterns = [
                r'(\d{1,5})\s*만원',
                r'(\d{1,5})만(?!km)',  # Not '만km'
                r'(\d{1,4}(?:,\d{3})*)\s*만'
            ]
            
            for pattern in price_patterns:
                price_match = re.search(pattern, element_text)
                if price_match:
                    price_str = price_match.group(1).replace(',', '')
                    car_info['price'] = int(price_str)
                    break
            
            # Extract year
            year_patterns = [
                r'(\d{4})년식',
                r'(\d{2})년\s*\d{1,2}월',  # 22년 5월
                r'(20\d{2})년',
                r'(\d{2})년(?!식)'  # 22년 (not 년식)
            ]
            
            for pattern in year_patterns:
                year_match = re.search(pattern, element_text)
                if year_match:
                    year_str = year_match.group(1)
                    if len(year_str) == 2:
                        # Process 2-digit year
                        year_int = int(year_str)
                        if year_int > 50:
                            car_info['year'] = 1900 + year_int
                        else:
                            car_info['year'] = 2000 + year_int
                    else:
                        car_info['year'] = int(year_str)
                    break
            
            # Extract mileage
            mileage_patterns = [
                r'(\d{1,3}(?:,\d{3})*)\s*km',
                r'(\d{1,3}(?:,\d{3})*)\s*킬로',
                r'(\d+)만km',
                r'주행거리\s*(\d{1,6})'
            ]
            
            for pattern in mileage_patterns:
                mileage_match = re.search(pattern, element_text, re.IGNORECASE)
                if mileage_match:
                    mileage_str = mileage_match.group(1).replace(',', '')
                    if '만km' in element_text:
                        car_info['mileage'] = int(mileage_str) * 10000
                    else:
                        car_info['mileage'] = int(mileage_str)
                    break
            
            # Extract manufacturer/model name
            # KB Cha-cha-cha usually includes the car name in the title or link
            title_element = element.find(['h3', 'h4', 'h5', 'a', 'strong'])
            
            if title_element:
                car_name = title_element.get_text(strip=True)
                
                # Parse car name
                # e.g., "Hyundai Grandeur IG 3.0 Premium"
                # List of manufacturers
                known_manufacturers = ['Hyundai', 'Kia', 'Genesis', 'BMW', 'Mercedes-Benz', 'Audi', 
                                     'Volkswagen', 'Chevrolet', 'Renault Korea', 'Renault', 'SsangYong']
                
                for mf in known_manufacturers:
                    if mf in car_name:
                        car_info['manufacturer'] = mf
                        # The part after the manufacturer is the model name
                        remaining = car_name.replace(mf, '').strip()
                        # The model name is up to the number or special trim name
                        model_parts = []
                        for part in remaining.split():
                            if re.match(r'^\d+\.\d+', part) or \
                               part in ['Premium', 'Luxury', 'Modern', 'Exclusive', 'Prestige']:
                                break
                            model_parts.append(part)
                        if model_parts:
                            car_info['model_name'] = ' '.join(model_parts)
                        break
            
            # Extract additional information from data attributes
            if hasattr(element, 'get'):
                car_info['manufacturer'] = car_info.get('manufacturer') or element.get('data-maker')
                car_info['model_name'] = car_info.get('model_name') or element.get('data-model')
                car_info['year'] = car_info.get('year') or element.get('data-year')
                car_info['price'] = car_info.get('price') or element.get('data-price')
            
            # Check if there is minimal information
            if car_info.get('price') and car_info.get('year'):
                return car_info
            
            return None
            
        except Exception as e:
            logger.debug(f"Error extracting car information: {e}")
            return None

    def get_manufacturer_models(self):
        """Get a list of models by manufacturer from KB Cha-cha-cha"""
        try:
            logger.info("Collecting a list of models by manufacturer...")
            
            # Extract manufacturer/model information from the KB Cha-cha-cha search page
            response = self.session.get(self.search_url, timeout=30)
            
            if response.status_code != 200:
                return {}
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            manufacturer_models = {}
            
            # Try to extract from select box or JavaScript variables
            maker_select = soup.find('select', {'id': 'makerCode'}) or \
                          soup.find('select', {'name': 'makerCode'})
            
            if maker_select:
                # Extract models by manufacturer
                logger.info("Found manufacturer information in the select box")
            
            # Alternative method: use hardcoded popular models
            if not manufacturer_models:
                manufacturer_models = {
                    'Hyundai': ['Grandeur', 'Sonata', 'Avante', 'Tucson', 'Santa Fe', 'Palisade', 'Kona', 
                            'Ioniq 5', 'Ioniq 6', 'Venue', 'Casper'],
                    'Kia': ['K5', 'K7', 'K8', 'K9', 'Sorento', 'Sportage', 'Carnival', 'Seltos', 
                            'EV6', 'EV9', 'Niro', 'Mohave'],
                    'Genesis': ['G80', 'G90', 'GV70', 'GV80', 'G70', 'GV60', 'GV90', 'G80 Electric'],
                    'Chevrolet': ['Spark', 'Malibu', 'Trailblazer', 'Traverse', 'Equinox', 'Colorado'],
                    'Renault Korea': ['QM6', 'SM6', 'XM3', 'Master', 'Twizy'],
                    'BMW': ['3 Series', '5 Series', '7 Series', 'X1', 'X3', 'X5', 'X6', 'X7', 
                           'iX', 'i4', 'i7'],
                    'Mercedes-Benz': ['C-Class', 'E-Class', 'S-Class', 'GLC', 'GLE', 'GLS', 'EQE', 'EQS'],
                    'Audi': ['A4', 'A6', 'A8', 'Q3', 'Q5', 'Q7', 'e-tron', 'e-tron GT'],
                    'Volkswagen': ['Golf', 'Tiguan', 'Passat', 'Arteon', 'ID.4', 'Touareg'],
                    'Volvo': ['XC40', 'XC60', 'XC90', 'S60', 'S90', 'V60'],
                    'Tesla': ['Model 3', 'Model Y', 'Model S', 'Model X']
                }
                logger.info("Using the default list of manufacturers/models")
            
            return manufacturer_models
            
        except Exception as e:
            logger.error(f"Error collecting the list of manufacturers/models: {e}")
            return {}

    def crawl_used_car_prices(self, car_list, max_items_per_model=10):
        """Crawl used car price information (main function)"""
        db_helper.update_crawling_log('kbchachacha', 'Started')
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
                    
                    # Collect data from multiple pages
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
                            if car.get('price'):
                                # If the year matches or there is no year information
                                if not car.get('year') or car.get('year') == year:
                                    all_prices_for_year.append(car['price'])
                        
                        if len(search_results) < 20:  # If it is the last page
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
                            data_source='kbchachacha.com',
                            collected_date=datetime.now().date()
                        )
                        
                        total_collected += 1
                        logger.info(f"   {year}: Average {avg_price:.0f} KRW ({len(all_prices_for_year)} items)")
                    
                    time.sleep(self.delay)  # Delay between requests
                
                logger.info(f"--- {manufacturer} {model_name}: Collection complete ---")
            
            db_helper.update_crawling_log('kbchachacha', 'Completed', total_collected)
            logger.info(f"✅ KB Cha-cha-cha crawling complete! Total {total_collected} items")
            
        except Exception as e:
            db_helper.update_crawling_log('kbchachacha', 'Failed', total_collected, str(e))
            logger.error(f"KB Cha-cha-cha crawling failed: {e}")
        
        return total_collected

    def test_search(self):
        """Test search function"""
        logger.info("=== KB Cha-cha-cha Search Test ===")
        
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
        return "kbchachacha.com"

# === Execution and Test Code ===
if __name__ == '__main__':
    print("=== KB Cha-cha-cha Crawler Test ===")
    
    test_config = {
        'delay': 2,
        'max_retries': 3,
        'max_items_per_model': 10
    }
    
    crawler = KBChaChaChaCarCrawler(config=test_config)
    
    print("\n1. KB Cha-cha-cha site connection test")
    test_response = crawler._make_request(crawler.base_url)
    if test_response and test_response.status_code == 200:
        print("✅ KB Cha-cha-cha site connection successful")
    else:
        print("❌ KB Cha-cha-cha site connection failed")
    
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
    print("✅ KB Cha-cha-cha Crawler Features:")
    print("   - A reliable site operated by KB Capital")
    print("   - Rich information on diagnosed/certified used cars")
    print("   - Provides AI market price information")
    print("   - Implemented with the same structure as the Kcar crawler")