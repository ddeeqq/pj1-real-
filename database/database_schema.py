"""
Database Schema Definition and Initialization
"""
import mysql.connector
from mysql.connector import Error
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.config import DATABASE_CONFIG

class DatabaseManager:
    def __init__(self):
        self.config = DATABASE_CONFIG.copy()
        self.database_name = self.config.pop('database')
        
    def create_database(self):
        """Create database"""
        try:
            connection = mysql.connector.connect(**self.config)
            cursor = connection.cursor()
            
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"SUCCESS: Database '{self.database_name}' created/verified successfully")
            
            cursor.close()
            connection.close()
            
        except Error as e:
            print(f"ERROR: Database creation error: {e}")
            
    def get_connection(self):
        """Return database connection"""
        try:
            self.config['database'] = self.database_name
            return mysql.connector.connect(**DATABASE_CONFIG)
        except Error as e:
            print(f"ERROR: Connection error: {e}")
            return None
            
    def create_tables(self):
        """Create all tables"""
        connection = self.get_connection()
        if not connection:
            return
            
        cursor = connection.cursor()
        
        # 1. Car Model Master Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS CarModel (
            model_id INT AUTO_INCREMENT PRIMARY KEY,
            manufacturer VARCHAR(50) NOT NULL,
            model_name VARCHAR(100) NOT NULL,
            segment VARCHAR(50),
            fuel_type VARCHAR(30),
            release_year INT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            UNIQUE KEY unique_model (manufacturer, model_name, release_year),
            INDEX idx_manufacturer (manufacturer),
            INDEX idx_model_name (model_name)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 2. Car Registration Statistics Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS RegistrationStats (
            stat_id INT AUTO_INCREMENT PRIMARY KEY,
            model_id INT,
            region VARCHAR(50),
            registration_date DATE,
            registration_count INT DEFAULT 0,
            cumulative_count INT DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (model_id) REFERENCES CarModel(model_id) ON DELETE CASCADE,
            INDEX idx_date (registration_date),
            INDEX idx_region (region)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 3. Used Car Price Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS UsedCarPrice (
            price_id INT AUTO_INCREMENT PRIMARY KEY,
            model_id INT,
            year INT,
            mileage_range VARCHAR(50),
            avg_price DECIMAL(12, 2),
            min_price DECIMAL(12, 2),
            max_price DECIMAL(12, 2),
            sample_count INT DEFAULT 0,
            data_source VARCHAR(50),
            collected_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (model_id) REFERENCES CarModel(model_id) ON DELETE CASCADE,
            INDEX idx_year (year),
            INDEX idx_collected_date (collected_date)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 4. New Car Price Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS NewCarPrice (
            price_id INT AUTO_INCREMENT PRIMARY KEY,
            model_id INT,
            trim_name VARCHAR(100),
            base_price DECIMAL(12, 2),
            options TEXT,
            total_price DECIMAL(12, 2),
            promotion_discount DECIMAL(12, 2) DEFAULT 0,
            valid_from DATE,
            valid_until DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (model_id) REFERENCES CarModel(model_id) ON DELETE CASCADE,
            INDEX idx_trim (trim_name),
            INDEX idx_valid_date (valid_from, valid_until)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 5. Recall Information Table (Integrated Version)
        # This table is replaced by the later defined recall_info table.
        
        # 6. Preferred Age Group Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS Demographics (
            demo_id INT AUTO_INCREMENT PRIMARY KEY,
            model_id INT,
            age_group VARCHAR(20),
            preference_score DECIMAL(5, 2),
            gender VARCHAR(10),
            analysis_date DATE,
            data_source VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (model_id) REFERENCES CarModel(model_id) ON DELETE CASCADE,
            INDEX idx_age_group (age_group)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 7. FAQ Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS FAQ (
            faq_id INT AUTO_INCREMENT PRIMARY KEY,
            model_id INT,
            question TEXT NOT NULL,
            answer TEXT,
            category VARCHAR(50),
            view_count INT DEFAULT 0,
            helpful_count INT DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (model_id) REFERENCES CarModel(model_id) ON DELETE CASCADE,
            INDEX idx_category (category),
            FULLTEXT idx_question_answer (question, answer)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 8. Crawling Log Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS CrawlingLog (
            log_id INT AUTO_INCREMENT PRIMARY KEY,
            source VARCHAR(50),
            status ENUM('Started', 'In Progress', 'Completed', 'Failed') DEFAULT 'Started',
            records_collected INT DEFAULT 0,
            error_message TEXT,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP NULL,
            INDEX idx_source (source),
            INDEX idx_status (status),
            INDEX idx_started_at (started_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 9. User Search History Table (for future personalization features)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS SearchHistory (
            search_id INT AUTO_INCREMENT PRIMARY KEY,
            session_id VARCHAR(100),
            model_id INT,
            search_type VARCHAR(50),
            budget_range VARCHAR(50),
            search_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (model_id) REFERENCES CarModel(model_id) ON DELETE CASCADE,
            INDEX idx_session (session_id),
            INDEX idx_timestamp (search_timestamp)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 10. Price History Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS PriceHistory (
            history_id INT AUTO_INCREMENT PRIMARY KEY,
            model_id INT,
            price_type ENUM('Used Car', 'New Car'),
            price DECIMAL(12, 2),
            recorded_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (model_id) REFERENCES CarModel(model_id) ON DELETE CASCADE,
            INDEX idx_recorded_date (recorded_date),
            INDEX idx_price_type (price_type)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 11. Recall Information Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS RecallInfo (
            id INT PRIMARY KEY AUTO_INCREMENT,
            model_id INT,
            recall_number VARCHAR(50),
            recall_date DATE,
            recall_title VARCHAR(300),
            recall_reason TEXT,
            defect_content TEXT,
            correction_method TEXT,
            production_period VARCHAR(100),
            affected_units INT DEFAULT 0,
            target_quantity INT DEFAULT 0,
            corrected_quantity INT DEFAULT 0,
            correction_rate DECIMAL(5,2) DEFAULT 0.00,
            severity_level VARCHAR(20) DEFAULT 'Unknown',
            recall_type VARCHAR(20) DEFAULT 'Safety',
            device_category VARCHAR(50),
            recall_status VARCHAR(20) DEFAULT 'In Progress',
            detail_url TEXT,
            source VARCHAR(50) DEFAULT 'car.go.kr',
            collected_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (model_id) REFERENCES CarModel(model_id),
            INDEX idx_recall_date (recall_date),
            INDEX idx_model_severity (model_id, severity_level),
            INDEX idx_collected_date (collected_date)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)

        # 12. Car Recall History Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS car_recall_history (
            id INT PRIMARY KEY AUTO_INCREMENT,
            car_number VARCHAR(20),
            vin VARCHAR(50),
            model_id INT,
            recall_id INT,
            check_date DATE,
            recall_status VARCHAR(20),
            correction_completed BOOLEAN DEFAULT FALSE,
            correction_date DATE,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (model_id) REFERENCES CarModel(model_id),
            FOREIGN KEY (recall_id) REFERENCES RecallInfo(id),
            INDEX idx_car_number (car_number),
            INDEX idx_check_date (check_date),
            UNIQUE KEY unique_car_recall (car_number, recall_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)

        # 13. Recall Statistics Table
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS recall_statistics (
            id INT PRIMARY KEY AUTO_INCREMENT,
            manufacturer VARCHAR(50),
            model_name VARCHAR(100),
            year INT,
            total_recalls INT DEFAULT 0,
            critical_recalls INT DEFAULT 0,
            severe_recalls INT DEFAULT 0,
            moderate_recalls INT DEFAULT 0,
            minor_recalls INT DEFAULT 0,
            total_affected_units INT DEFAULT 0,
            avg_correction_rate DECIMAL(5,2) DEFAULT 0.00,
            last_recall_date DATE,
            analysis_date DATE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY unique_model_year (manufacturer, model_name, year),
            INDEX idx_manufacturer (manufacturer),
            INDEX idx_analysis_date (analysis_date)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        connection.commit()
        print("SUCCESS: All tables (including recall tables) created successfully!")
        
        cursor.close()
        connection.close()
        
    def initialize_with_sample_data(self):
        """Initialize database and generate sample data"""
        self.create_database()
        self.create_tables()
        
        # Utilize functionality from init_data.py
        try:
            from init_data import DataInitializer
            initializer = DataInitializer()
            initializer.initialize_all()
            print("SUCCESS: Database initialization and sample data generation complete")
        except ImportError as e:
            print(f"WARNING: init_data module not found: {e}")
            print("Inserting basic sample data directly.")
            self._insert_basic_sample_data()
    
    def _insert_basic_sample_data(self):
        """Insert basic sample data (fallback)"""
        connection = self.get_connection()
        if not connection:
            return
            
        cursor = connection.cursor()
        
        # Basic car model data
        sample_models = [
            ('Hyundai', 'Grandeur IG', 'Mid-size', 'Gasoline', 2017),
            ('Hyundai', 'Sonata DN8', 'Mid-size', 'Gasoline', 2019),
            ('Hyundai', 'Avante CN7', 'Compact', 'Gasoline', 2020),
            ('Kia', 'K5 DL3', 'Mid-size', 'Gasoline', 2019),
            ('Kia', 'K7 Premier', 'Mid-size', 'Gasoline', 2021),
            ('Genesis', 'G80', 'Mid-size', 'Gasoline', 2020),
            ('Hyundai', 'Tucson NX4', 'SUV', 'Gasoline', 2020),
            ('Kia', 'Sorento MQ4', 'SUV', 'Diesel', 2020),
        ]
        
        for model_data in sample_models:
            try:
                cursor.execute("""
                    INSERT INTO CarModel (manufacturer, model_name, segment, fuel_type, release_year)
                    VALUES (%s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE updated_at = CURRENT_TIMESTAMP
                """, model_data)
            except Error as e:
                print(f"Error inserting sample data: {e}")
                
        connection.commit()
        print("SUCCESS: Basic sample data inserted successfully!")
        
        cursor.close()
        connection.close()

    def reset_database(self):
        """Reset the database (Warning: all data will be deleted)"""
        response = input("WARNING: All data will be deleted. Do you want to continue? (yes/no): ")
        if response.lower() != 'yes':
            print("Initialization canceled")
            return
            
        connection = self.get_connection()
        if not connection:
            return
            
        cursor = connection.cursor()
        cursor.execute(f"DROP DATABASE IF EXISTS {self.database_name}")
        cursor.close()
        connection.close()
        
        print("SUCCESS: Database deleted successfully")
        
        # Recreate
        self.initialize_with_sample_data()

# Execution code
if __name__ == "__main__":
    db_manager = DatabaseManager()
    
    print("=" * 50)
    print("=== Used vs New Car Analysis System - Database Setup ===")
    print("=" * 50)
    
    # Create database
    db_manager.create_database()
    
    # Create tables
    db_manager.create_tables()
    
    # Insert sample data
    db_manager.initialize_with_sample_data()
    
    print("\nSUCCESS: Database setup complete!")