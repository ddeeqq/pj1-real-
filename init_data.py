"""
Sample Data Generation and Initialization Script
"""
import random
import pandas as pd
from datetime import datetime, timedelta
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from database.db_helper import db_helper
from config.config import POPULAR_MODELS, CAR_SEGMENTS
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataInitializer:
    def __init__(self):
        self.regions = ['Seoul', 'Gyeonggi', 'Incheon', 'Busan', 'Daegu', 'Daejeon', 'Gwangju', 'Ulsan', 'Sejong', 
                       'Gangwon', 'Chungbuk', 'Chungnam', 'Jeonbuk', 'Jeonnam', 'Gyeongbuk', 'Gyeongnam', 'Jeju']
        
    def create_sample_cars(self):
        """Create sample car data"""
        logger.info("Creating sample car data...")
        
        sample_cars = []
        for manufacturer, models in POPULAR_MODELS.items():
            for model in models:
                # Find segment
                segment = None
                for seg, seg_models in CAR_SEGMENTS.items():
                    if any(m in model for m in seg_models):
                        segment = seg
                        break
                
                # Determine fuel type
                fuel_types = ['Gasoline', 'Diesel', 'Hybrid', 'LPG', 'Electric']
                fuel_weights = [0.5, 0.3, 0.1, 0.05, 0.05]
                fuel_type = random.choices(fuel_types, fuel_weights)[0]
                
                # Release year
                release_year = random.randint(2018, 2024)
                
                sample_cars.append({
                    'manufacturer': manufacturer,
                    'model_name': model,
                    'segment': segment or 'Mid-size',
                    'fuel_type': fuel_type,
                    'release_year': release_year
                })
                
        # Save to DB
        for car in sample_cars:
            db_helper.insert_car_model(**car)
            
        logger.info(f"Successfully created {len(sample_cars)} car models")
        return sample_cars
    
    def create_sample_prices(self, num_records=100):
        """Create sample price data"""
        logger.info("Creating sample price data...")
        
        # Get all car models
        models_df = db_helper.get_car_models()
        
        if models_df.empty:
            logger.warning("No car models found. Please create car data first.")
            return
        
        for _, model in models_df.iterrows():
            model_id = model['model_id']
            
            # Create used car prices (by year, by mileage)
            for year in range(2019, 2024):
                for mileage_range in ['Under 30,000km', '30,000-50,000km', '50,000-70,000km', '70,000-100,000km', '100,000-150,000km']:
                    # Set base price (by segment)
                    base_prices = {
                        'Compact': 800, 'Small': 1500, 'Mid-size': 2500,
                        'Large': 3500, 'Full-size': 5000, 'Small SUV': 2000,
                        'Mid-size SUV': 3000, 'Large SUV': 4500
                    }
                    
                    base_price = base_prices.get(model['segment'], 2500)
                    
                    # Depreciation by year
                    year_diff = 2024 - year
                    depreciation = 0.85 ** year_diff
                    
                    # Depreciation by mileage
                    mileage_depreciation = {
                        'Under 30,000km': 1.0,
                        '30,000-50,000km': 0.95,
                        '50,000-70,000km': 0.90,
                        '70,000-100,000km': 0.85,
                        '100,000-150,000km': 0.80
                    }
                    
                    avg_price = base_price * depreciation * mileage_depreciation[mileage_range]
                    min_price = avg_price * 0.9
                    max_price = avg_price * 1.1
                    
                    db_helper.insert_used_car_price(
                        model_id=model_id,
                        year=year,
                        mileage_range=mileage_range,
                        avg_price=round(avg_price),
                        min_price=round(min_price),
                        max_price=round(max_price),
                        sample_count=random.randint(5, 50),
                        data_source='sample'
                    )
            
            # Create new car prices
            trims = ['Base', 'Premium', 'Ultimate']
            for i, trim in enumerate(trims):
                base_price = base_prices.get(model['segment'], 2500) * (1 + i * 0.2)
                
                db_helper.insert_new_car_price(
                    model_id=model_id,
                    trim_name=trim,
                    base_price=round(base_price),
                    total_price=round(base_price * 1.1),
                    promotion_discount=round(base_price * 0.05)
                )
                
        logger.info("Successfully created price data")
    
    def create_sample_registrations(self, num_records=500):
        """Create sample registration statistics"""
        logger.info("Creating sample registration statistics...")
        
        models_df = db_helper.get_car_models()
        
        if models_df.empty:
            logger.warning("No car models found.")
            return
        
        # Collect data for batch processing
        batch_data = []
        
        # Create registration data for each model by region
        for _, model in models_df.iterrows():
            model_id = model['model_id']
            
            # Popularity weight (by manufacturer)
            popularity = {
                'Hyundai': 1.5, 'Kia': 1.3, 'Genesis': 0.8,
                'Chevrolet': 0.7, 'BMW': 0.6, 'Mercedes-Benz': 0.6
            }
            
            weight = popularity.get(model['manufacturer'], 1.0)
            
            # Create data for the last 30 days
            for days_ago in range(30):
                date = datetime.now().date() - timedelta(days=days_ago)
                
                for region in random.sample(self.regions, k=random.randint(3, 8)):
                    count = random.randint(10, 100) * weight
                    cumulative = count * random.randint(50, 200)
                    
                    batch_data.append((
                        model_id, region, date, int(count), int(cumulative)
                    ))
        
        # Insert in a single batch
        if batch_data:
            query = """
            INSERT INTO RegistrationStats 
            (model_id, region, registration_date, registration_count, cumulative_count)
            VALUES (%s, %s, %s, %s, %s)
            """
            db_helper.execute_many(query, batch_data)
        
        logger.info("Successfully created registration statistics")
    
    def create_sample_recalls(self):
        """Create sample recall information"""
        logger.info("Creating sample recall information...")
        
        models_df = db_helper.get_car_models()
        
        recall_titles = [
            "Potential for engine oil leakage",
            "Premature brake pad wear",
            "Potential for airbag malfunction",
            "Exceeding emissions standards",
            "Steering system malfunction",
            "Fuel pump defect",
            "Electrical system short circuit",
            "Transmission malfunction",
            "Coolant leakage",
            "Tire pressure sensor error"
        ]
        
        for _, model in models_df.iterrows():
            # Create 0-3 recalls randomly
            num_recalls = random.randint(0, 3)
            
            for _ in range(num_recalls):
                recall_date = datetime.now().date() - timedelta(days=random.randint(30, 365))
                title = random.choice(recall_titles)
                
                # Determine severity
                if 'airbag' in title or 'brake' in title or 'steering' in title:
                    severity = 'Very Severe'
                elif 'engine' in title or 'transmission' in title:
                    severity = 'Severe'
                elif 'emissions' in title or 'fuel' in title:
                    severity = 'Moderate'
                else:
                    severity = 'Minor'
                
                # Process with a simple INSERT query
                query = """
                INSERT INTO RecallInfo (model_id, recall_date, recall_title, recall_reason, affected_units, severity_level)
                VALUES (%s, %s, %s, %s, %s, %s)
                """
                db_helper.execute_query(query, (
                    model['model_id'],
                    recall_date,
                    title,
                    f"Potential for safety issues due to {title}",
                    random.randint(100, 10000),
                    severity
                ), fetch=False)
        
        logger.info("Successfully created recall information")
    
    def create_sample_faq(self):
        """Create sample FAQ"""
        logger.info("Creating sample FAQ...")
        
        models_df = db_helper.get_car_models()
        
        faq_templates = [
            {
                'question': 'What is the fuel economy?',
                'answer': 'City {city}km/L, highway {highway}km/L, combined {combined}km/L.',
                'category': 'Performance'
            },
            {
                'question': 'What is the warranty period?',
                'answer': 'General warranty is 3 years/60,000km, engine/transmission is 5 years/100,000km.',
                'category': 'Warranty'
            },
            {
                'question': 'What are the safety options?',
                'answer': 'Forward collision-avoidance assist, lane keeping assist, and blind-spot collision warning are standard.',
                'category': 'Safety'
            },
            {
                'question': 'How much does maintenance cost?',
                'answer': 'Regular inspection costs 100,000-200,000 KRW per session, and the replacement cycle for consumables can be found in the vehicle manual.',
                'category': 'Maintenance'
            },
            {
                'question': 'What should I watch out for when buying a used car?',
                'answer': 'Be sure to check the accident history, whether it has been flooded, and whether the mileage has been tampered with, and carefully review the performance inspection report.',
                'category': 'Purchase Tip'
            }
        ]
        
        for _, model in models_df.iterrows():
            # Create 3-5 FAQs for each model
            num_faqs = random.randint(3, 5)
            selected_faqs = random.sample(faq_templates, num_faqs)
            
            for faq in selected_faqs:
                # Generate random fuel economy information
                if 'fuel economy' in faq['question']:
                    answer = faq['answer'].format(
                        city=random.randint(8, 15),
                        highway=random.randint(12, 20),
                        combined=random.randint(10, 17)
                    )
                else:
                    answer = faq['answer']
                
                query = """
                INSERT INTO FAQ (model_id, question, answer, category, view_count, helpful_count)
                VALUES (%s, %s, %s, %s, %s, %s)
                """
                
                db_helper.execute_query(
                    query,
                    (model['model_id'], faq['question'], answer, faq['category'],
                     random.randint(10, 1000), random.randint(5, 100)),
                    fetch=False
                )
        
        logger.info("Successfully created FAQ")
    
    def initialize_all(self):
        """Initialize all sample data"""
        logger.info("Starting full sample data initialization...")
        
        # 1. Create car models
        self.create_sample_cars()
        
        # 2. Create price information
        self.create_sample_prices()
        
        # 3. Create registration statistics
        self.create_sample_registrations()
        
        # 4. Create recall information
        self.create_sample_recalls()
        
        # 5. Create FAQ
        self.create_sample_faq()
        
        logger.info("Full sample data initialization completed!")
        
        # Print statistics
        stats = {
            'CarModel': 'SELECT COUNT(*) as cnt FROM CarModel',
            'UsedCarPrice': 'SELECT COUNT(*) as cnt FROM UsedCarPrice',
            'NewCarPrice': 'SELECT COUNT(*) as cnt FROM NewCarPrice',
            'RegistrationStats': 'SELECT COUNT(*) as cnt FROM RegistrationStats',
            'RecallInfo': 'SELECT COUNT(*) as cnt FROM RecallInfo',
            'FAQ': 'SELECT COUNT(*) as cnt FROM FAQ'
        }
        
        logger.info("\nGenerated data statistics:")
        for table, query in stats.items():
            result = db_helper.execute_query(query)
            count = result[0]['cnt'] if result else 0
            logger.info(f"   {table}: {count} records")

# Execution
if __name__ == "__main__":
    initializer = DataInitializer()
    
    print("=" * 50)
    print("Sample Data Generation Tool")
    print("=" * 50)
    print("1. Initialize all data")
    print("2. Create car models only")
    print("3. Create price information only")
    print("4. Create registration statistics only")
    print("5. Create recall information only")
    print("6. Create FAQ only")
    print("=" * 50)
    
    choice = input("Select (1-6): ")
    
    if choice == '1':
        initializer.initialize_all()
    elif choice == '2':
        initializer.create_sample_cars()
    elif choice == '3':
        initializer.create_sample_prices()
    elif choice == '4':
        initializer.create_sample_registrations()
    elif choice == '5':
        initializer.create_sample_recalls()
    elif choice == '6':
        initializer.create_sample_faq()
    else:
        print("Invalid choice.")