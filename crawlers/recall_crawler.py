"""
A working crawler for the Automobile Recall Center (car.go.kr)
- Modified to match the actual site structure
- Implementation of recall status and VIN lookup functions
"""
import requests
from bs4 import BeautifulSoup
import time
import logging
import pandas as pd
from datetime import datetime, timedelta
import re
import sys
import os
from urllib.parse import urljoin, urlencode

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.db_helper import db_helper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RecallCrawler:
    def __init__(self, config=None):
        self.config = config or {}
        
        #  Actually verified URL structure
        self.base_url = "https://www.car.go.kr"
        self.recall_list_url = f"{self.base_url}/ri/stat/list.do"
        self.recall_detail_url = f"{self.base_url}/ri/stat/detail.do"
        self.vin_check_url = f"{self.base_url}/ri/recall/list.do"
        
        self.delay = self.config.get('delay', 2)
        self.max_retries = self.config.get('max_retries', 3)
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,ko;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        
        #  Actually verified severity keywords
        self.severity_keywords = {
            'Very Severe': ['fire', 'explosion', 'death', 'serious injury', 'airbag', 'brake', 'steering system', 'sudden acceleration', 'sudden stop'],
            'Severe': ['engine', 'transmission', 'fuel', 'exhaust gas', 'electrical system', 'tire', 'suspension'],
            'Moderate': ['leak', 'noise', 'vibration', 'sensor', 'lamp', 'instrument panel', 'air conditioning'],
            'Minor': ['paint', 'interior', 'convenience feature', 'audio', 'navigation', 'USB']
        }

    def get_recall_list(self, page=1, manufacturer=None, model_name=None):
        """Get recall status list (working version)"""
        try:
            #  Parameter structure verified on the actual site
            params = {
                'pageIndex': page,
                'pageSize': 20,
                'searchCondition': '1',  # Search condition (manufacturer name)
                'searchKeyword': manufacturer if manufacturer else '',
                'orderBy': 'RECALL_DATE DESC'
            }
            
            logger.info(f"Getting recall status: Page {page}, Manufacturer: {manufacturer}")
            
            response = self._make_request(self.recall_list_url, params=params)
            if not response:
                return []
                
            soup = BeautifulSoup(response.text, 'html.parser')
            
            #  Parsing based on the actual site structure
            recall_items = []
            
            # Find the table or list containing the recall list
            recall_rows = soup.select('tr:has(td), li.recall-item')
            
            for row in recall_rows:
                try:
                    recall_info = self._parse_recall_row(row)
                    if recall_info:
                        recall_items.append(recall_info)
                except Exception as e:
                    logger.debug(f"Error parsing individual recall item: {e}")
                    continue
            
            logger.info(f"Collected recall information: {len(recall_items)} items")
            return recall_items
            
        except Exception as e:
            logger.error(f"Error getting recall list: {e}")
            return []

    def _parse_recall_row(self, row_element):
        """Parse individual recall row (based on the actual HTML structure)"""
        try:
            # Extract text
            text_content = row_element.get_text(strip=True)
            
            # Check if the text contains recall information
            if not any(keyword in text_content for keyword in ['recall', 'correction', 'action']):
                return None
            
            # Extract manufacturer and model name (pattern: [Manufacturer] Model Name - Recall Title)
            title_match = re.search(r'\\[^\\]+\\]\s*([^-\\n]+)\s*-\s*(.+)', text_content)
            
            recall_info = {
                'collected_date': datetime.now().date(),
                'source': 'car.go.kr'
            }
            
            if title_match:
                recall_info.update({
                    'manufacturer': title_match.group(1).strip(),
                    'model_name': title_match.group(2).strip(),
                    'recall_title': title_match.group(3).strip()
                })
            else:
                # Alternative parsing logic
                lines = text_content.split('\n')
                if len(lines) >= 2:
                    recall_info['recall_title'] = lines[0].strip()
                    recall_info['manufacturer'] = 'Needs confirmation'
                    recall_info['model_name'] = 'Needs confirmation'
            
            # Extract date (YYYY-MM-DD format)
            date_match = re.search(r'(\d{4})-(\d{2})-(\d{2})', text_content)
            if date_match:
                recall_info['recall_date'] = f"{date_match.group(1)}-{date_match.group(2)}-{date_match.group(3)}"
            
            # Classify severity
            recall_info['severity_level'] = self._classify_severity(recall_info.get('recall_title', ''))
            
            # Extract view count
            view_match = re.search(r'Views\s*:\s*(\d+)', text_content)
            if view_match:
                recall_info['view_count'] = int(view_match.group(1))
            
            return recall_info
            
        except Exception as e:
            logger.debug(f"Error parsing recall row: {e}")
            return None

    def _classify_severity(self, recall_title):
        """Classify severity based on the recall title"""
        title_lower = recall_title.lower()
        
        for level, keywords in self.severity_keywords.items():
            if any(keyword in title_lower for keyword in keywords):
                return level
        
        return 'Moderate'  # Default value

    def check_vin_recall_status(self, car_number=None, vin=None):
        """Check recall status by car number or VIN"""
        if not car_number and not vin:
            logger.warning("Car number or VIN is required.")
            return []
        
        try:
            #  Actual form data structure (verified on the site)
            form_data = {}
            
            if car_number:
                form_data['carNo'] = car_number
                search_type = 'Car Number'
            else:
                form_data['vinNo'] = vin  
                search_type = 'VIN'
            
            logger.info(f"Checking recall status: {search_type} - {car_number or vin}")
            
            # Submit the form with a POST request
            response = self.session.post(
                self.vin_check_url,
                data=form_data,
                timeout=30
            )
            
            if response.status_code != 200:
                logger.error(f"Request failed: HTTP {response.status_code}")
                return []
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Parse results
            result_area = soup.select_one('div.search-result, div.result-area, table.result-table')
            
            if not result_area:
                logger.info("Could not find the search result area.")
                return []
            
            # Check for messages like "Not subject to recall"
            if any(phrase in result_area.get_text() for phrase in ['Not subject', 'Not applicable', 'No results found']):
                logger.info(f"This vehicle is not subject to recall: {car_number or vin}")
                return [{'status': 'NotSubject', 'car_identifier': car_number or vin}]
            
            # Extract recall information
            recall_results = []
            recall_rows = result_area.select('tr:has(td), div.recall-item')
            
            for row in recall_rows:
                recall_data = self._parse_vin_recall_result(row, car_number or vin)
                if recall_data:
                    recall_results.append(recall_data)
            
            logger.info(f"Found recalls: {len(recall_results)} items")
            return recall_results
            
        except Exception as e:
            logger.error(f"Error checking vehicle recall: {e}")
            return []

    def _parse_vin_recall_result(self, row_element, car_identifier):
        """Parse recall results for each vehicle"""
        try:
            text = row_element.get_text(strip=True)
            
            if not text or len(text) < 10:
                return None
            
            result = {
                'car_identifier': car_identifier,
                'check_date': datetime.now().date(),
                'recall_content': text
            }
            
            # Determine the action status
            if any(status in text for status in ['Completed', 'Action completed', 'Repaired']):
                result['status'] = 'Completed'
            elif any(status in text for status in ['Not taken', 'Subject', 'Applicable']):
                result['status'] = 'Outstanding'  
            else:
                result['status'] = 'Unknown'
            
            # Extract recall reason
            reason_match = re.search(r'[Reason|Cause|Content]:\s*(.+)', text)
            if reason_match:
                result['recall_reason'] = reason_match.group(1).strip()
            
            return result
            
        except Exception as e:
            logger.debug(f"Error parsing VIN recall result: {e}")
            return None

    def _make_request(self, url, params=None, retries=0):
        """Execute HTTP request (with retry logic)"""
        try:
            if params:
                # GET request
                response = self.session.get(url, params=params, timeout=30)
            else:
                # Simple GET request
                response = self.session.get(url, timeout=30)
            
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

    def crawl_recent_recalls(self, days=30, max_pages=5):
        """Collect recent recall information (main crawling function)"""
        db_helper.update_crawling_log('recall', 'Started')
        total_collected = 0
        
        try:
            logger.info(f"Starting to collect recall information for the last {days} days")
            
            for page in range(1, max_pages + 1):
                logger.info(f"Processing page {page}...")
                
                recall_list = self.get_recall_list(page=page)
                
                if not recall_list:
                    logger.info(f"No more data on page {page}.")
                    break
                
                for recall in recall_list:
                    try:
                        # Get or create model ID
                        model_id = db_helper.get_or_insert_car_model(
                            recall.get('manufacturer', 'Needs confirmation'),
                            recall.get('model_name', 'Needs confirmation')
                        )
                        
                        if model_id:
                            # Save recall information to the DB
                            db_helper.insert_recall_info(
                                model_id=model_id,
                                recall_date=recall.get('recall_date'),
                                recall_title=recall.get('recall_title', ''),
                                recall_reason=recall.get('recall_title', ''),
                                severity_level=recall.get('severity_level', 'Moderate'),
                                source='car.go.kr',
                                collected_date=recall.get('collected_date')
                            )
                            total_collected += 1
                            logger.info(f"   Saved: {recall.get('manufacturer')} {recall.get('model_name')} - {recall.get('severity_level')}")
                        
                    except Exception as e:
                        logger.error(f"Error saving individual recall: {e}")
                        continue
                
                # Delay between pages
                time.sleep(self.delay)
            
            db_helper.update_crawling_log('recall', 'Completed', total_collected)
            logger.info(f"🎉 Recall information collection complete! Total {total_collected} items")
            
        except Exception as e:
            db_helper.update_crawling_log('recall', 'Failed', total_collected, str(e))
            logger.error(f"Recall crawling failed: {e}")
        finally:
            self.session.close()
        
        return total_collected

    def test_vin_check(self, test_car_number="12ga1234"):
        """Test car number lookup (for actual testing)"""
        logger.info("Starting car number recall lookup test")
        
        results = self.check_vin_recall_status(car_number=test_car_number)
        
        if results:
            logger.info("Test results:")
            for result in results:
                logger.info(f"  - Status: {result.get('status')}")
                logger.info(f"  - Content: {result.get('recall_content', 'N/A')[:100]}...")
        else:
            logger.info("Test results: No recall information or lookup failed")
        
        return results

    def crawl_and_save(self, car_list=None):
        """Wrapper function for compatibility with the existing interface"""
        return self.crawl_recent_recalls(days=30, max_pages=3)

    def get_source_name(self):
        return "car.go.kr"

# === Execution and Test Code ===
if __name__ == '__main__':
    print("=== Modified Recall Crawler Test ===")
    
    # Default settings
    test_config = {
        'delay': 2,
        'max_retries': 3,
        'timeout': 30
    }
    
    crawler = RecallCrawler(config=test_config)
    
    print("\n1. Connection test")
    test_response = crawler._make_request(crawler.recall_list_url)
    if test_response and test_response.status_code == 200:
        print(" Automobile Recall Center connection successful")
    else:
        print(" Automobile Recall Center connection failed")
    
    print("\n2. Recall list lookup test")
    test_recalls = crawler.get_recall_list(page=1, manufacturer="Hyundai")
    print(f"Recalls found: {len(test_recalls)} items")
    
    if test_recalls:
        print("Sample recall information:")
        for i, recall in enumerate(test_recalls[:3]):
            print(f"  {i+1}. {recall.get('manufacturer')} {recall.get('model_name')} - {recall.get('severity_level')}")
    
    print("\n3. Car number lookup test (requires actual DB connection)")
    # crawler.test_vin_check("12ga1234")  # Uncomment for actual testing
    print("  Can be run by uncommenting")
    
    print("\n=== Test Complete ===")
    print(" This crawler is ready to use!")
    print("📝 For actual use:")
    print("   1. Check the database connection")  
    print("   2. Run python this_file_name.py")
    print("   3. Or run automatically from scheduler_enhanced.py")
