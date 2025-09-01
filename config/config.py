"""
Project-wide configuration file - supports environment variables
"""
import os
from datetime import datetime
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Environment variable helper function
def get_env_var(key, default=None, var_type=str):
    """Safely get an environment variable with a type"""
    value = os.getenv(key)
    if value is None:
        return default
    
    if var_type == bool:
        if isinstance(value, bool):
            return value
        return str(value).lower() in ('true', '1', 'yes', 'on')
    elif var_type == int:
        try:
            return int(value)
        except (ValueError, TypeError):
            return default
    elif var_type == float:
        try:
            return float(value)
        except (ValueError, TypeError):
            return default
    return str(value)

# Project root path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')

# Environment variable-based database settings
DATABASE_CONFIG = {
    'host': get_env_var('DB_HOST', 'localhost'),
    'port': get_env_var('DB_PORT', 3306, int),
    'user': get_env_var('DB_USER', 'root'),
    'password': get_env_var('DB_PASSWORD', 'your_password'),
    'database': get_env_var('DB_NAME', 'car_analysis_db'),
    'charset': 'utf8',
    'auth_plugin': 'mysql_native_password',
    'connection_timeout': 60,
    'autocommit': True,
    'pool_reset_session': False
}



# Data file paths
DATA_FILES = {
    'registration': os.path.join(DATA_DIR, 'registration_stats.xlsx'),
    'used_car_prices': os.path.join(DATA_DIR, 'used_car_prices.csv'),
    'new_car_prices': os.path.join(DATA_DIR, 'new_car_prices.csv'),
    'recall_info': os.path.join(DATA_DIR, 'recall_info.csv'),
    'cache': os.path.join(DATA_DIR, 'cache')
}

# Environment variable-based logging settings
LOG_CONFIG = {
    'log_dir': os.path.join(PROJECT_ROOT, 'logs'),
    'log_file': f'car_analysis_{datetime.now().strftime("%Y%m%d")}.log',
    'log_level': get_env_var('LOG_LEVEL', 'INFO'),
    'log_to_file': get_env_var('LOG_TO_FILE', True, bool),
    'max_size_mb': get_env_var('LOG_MAX_SIZE_MB', 10, int),
    'backup_count': get_env_var('LOG_BACKUP_COUNT', 5, int)
}

# Environment variable-based Streamlit settings
STREAMLIT_CONFIG = {
    'page_title': get_env_var('STREAMLIT_PAGE_TITLE', '[AUTO] Data-Driven Used vs. New Car Cost-Effectiveness Analysis System'),
    'page_icon': get_env_var('STREAMLIT_PAGE_ICON', '[AUTO]'),
    'layout': get_env_var('STREAMLIT_LAYOUT', 'wide'),
    'initial_sidebar_state': get_env_var('STREAMLIT_SIDEBAR_STATE', 'expanded'),
    'host': get_env_var('STREAMLIT_HOST', 'localhost'),
    'port': get_env_var('STREAMLIT_PORT', 8501, int)
}

# Car manufacturer list
CAR_MANUFACTURERS = [
    'Hyundai', 'Kia', 'Genesis', 'Chevrolet', 'Renault Korea', 
    'SsangYong', 'BMW', 'Mercedes-Benz', 'Audi', 'Volkswagen', 
    'Toyota', 'Honda', 'Nissan', 'Mazda', 'Ford'
]

# Popular model list (initial data)
POPULAR_MODELS = {
    'Hyundai': ['Grandeur', 'Sonata', 'Avante', 'Tucson', 'Santa Fe', 'Palisade'],
    'Kia': ['K5', 'K3', 'K7', 'K8', 'Sorento', 'Sportage', 'Carnival'],
    'Genesis': ['G80', 'G90', 'GV70', 'GV80', 'G70'],
    'Chevrolet': ['Trailblazer', 'Equinox', 'Traverse'],
    'BMW': ['3 Series', '5 Series', '7 Series', 'X3', 'X5'],
    'Mercedes-Benz': ['E-Class', 'C-Class', 'S-Class', 'GLC', 'GLE']
}

# Car segment classification
CAR_SEGMENTS = {
    'Compact': ['Morning', 'Ray', 'Spark'],
    'Small': ['Avante', 'K3', 'Venue', 'Kona'],
    'Mid-size': ['K5', 'Sonata'],
    'Large': ['Grandeur', 'K8', 'G80'],
    'Full-size': ['G90', 'K9'],
    'Small SUV': ['Venue', 'Kona', 'Tivoli', 'Trailblazer'],
    'Mid-size SUV': ['Tucson', 'Sportage', 'Santa Fe'],
    'Large SUV': ['Palisade', 'Mohave', 'GV80']
}

# Analysis weight settings
ANALYSIS_WEIGHTS = {
    'price_weight': 0.4,      # Price weight
    'reliability_weight': 0.3, # Reliability weight
    'popularity_weight': 0.2,  # Popularity weight
    'age_weight': 0.1         # Age weight
}

# Environment variable-based crawling settings
CRAWLING_CONFIG = {
    'kcar': {
        'delay': get_env_var('KCAR_DELAY', 3, int),
        'max_items_per_model': get_env_var('KCAR_MAX_ITEMS', 20, int),
        'max_pages': get_env_var('KCAR_MAX_PAGES', 3, int),
        'search_url': 'https://www.kcar.com/bc/search'
    },
    'encar': {  # Maintain existing settings for compatibility
        'delay': get_env_var('ENCAR_DELAY', 2, int),
        'max_items_per_model': get_env_var('ENCAR_MAX_ITEMS', 20, int),
        'batch_size': get_env_var('ENCAR_BATCH_SIZE', 5, int),
        'search_url': 'http://www.encar.com/dc/dc_carsearchlist.do'
    },
    'recall': {
        'delay': get_env_var('RECALL_DELAY', 1, int),
        'max_items': get_env_var('RECALL_MAX_ITEMS', 50, int),
        'max_retries': 3,
        'timeout': 30,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        
        # Crawling target settings

        # Crawling target settings
        'target_manufacturers': [
            'Hyundai', 'Kia', 'Genesis', 'BMW', 'Mercedes-Benz', 'Audi', 
            'Toyota', 'Lexus', 'Nissan', 'Infiniti', 'Honda', 'Mazda',
            'Volkswagen', 'Bentley', 'Porsche', 'Volvo', 'Mini', 'Jaguar',
            'Land Rover', 'Ferrari', 'Lamborghini', 'McLaren', 'Tesla'
        ],

        # Keywords by severity
        'severity_keywords': {
            'Very Severe': ['fire', 'explosion', 'death', 'serious injury', 'airbag', 'brake', 'steering system'],
            'Severe': ['engine', 'transmission', 'fuel', 'exhaust gas', 'electrical system', 'tire'],
            'Moderate': ['leak', 'noise', 'vibration', 'sensor', 'lamp', 'instrument panel'],
            'Minor': ['paint', 'interior', 'convenience feature', 'audio', 'navigation']
        },

        # Crawling options
        'default_options': {
            'max_pages': 10,  # Maximum number of pages
            'page_size': 20,  # Items per page
            'date_range_days': 30,  # Default query period (days)
            'detail_crawling': True,  # Whether to crawl detail pages
            'save_statistics': True  # Whether to save statistical information
        },

        # Notification settings
        'notification': {
            'critical_recall_alert': True,  # Alert on critical recalls
            'daily_summary': False,  # Daily summary report
            'weekly_report': True,  # Weekly report
            'email_recipients': [],  # Notification recipients
            'slack_webhook': ''  # Slack webhook URL
        }
    },
    'public_data': {
        'file_path': get_env_var('PUBLIC_DATA_FILE_PATH', './data/cache/car_registration_data.xlsx')
    }
}

# Environment variable-based cache settings
CACHE_CONFIG = {
    'enable': get_env_var('CACHE_ENABLE', True, bool),
    'ttl': get_env_var('CACHE_TTL', 3600, int),
    'max_size': get_env_var('CACHE_MAX_SIZE', 100, int)
}

# Security settings
SECURITY_CONFIG = {
    'secret_key': get_env_var('SECRET_KEY', 'your-secret-key-here-change-this-in-production'),
    'encrypt_logs': get_env_var('ENCRYPT_LOGS', False, bool)
}

# Scheduler settings
SCHEDULER_CONFIG = {
    'enable': get_env_var('SCHEDULER_ENABLE', True, bool),
    'interval_hours': get_env_var('SCHEDULER_INTERVAL_HOURS', 24, int)
}

# Environment variable validation function
def validate_config():
    """Validate that required environment variables are set correctly"""
    required_vars = {
        'DB_PASSWORD': DATABASE_CONFIG['password'],
        'SECRET_KEY': SECURITY_CONFIG['secret_key']
    }
    
    warnings = []
    for var_name, value in required_vars.items():
        if value in ('your_password', 'your-secret-key-here-change-this-in-production'):
            warnings.append(f"{var_name} is set to the default value. Please change it for security.")
    
    return warnings

# Create directories
def create_directories():
    """Create necessary directories"""
    dirs = [DATA_DIR, LOG_CONFIG['log_dir'], DATA_FILES['cache']]
    for dir_path in dirs:
        os.makedirs(dir_path, exist_ok=True)

# Print configuration summary
def print_config_summary():
    """Print the current configuration summary"""
    print("\n[Configuration Information]")
    print(f"  Database: {DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}")
    print(f"  Log Level: {LOG_CONFIG['log_level']}")
    print(f"  Streamlit: {STREAMLIT_CONFIG['host']}:{STREAMLIT_CONFIG['port']}")
    print(f"  Scheduler: {'Enabled' if SCHEDULER_CONFIG['enable'] else 'Disabled'}")
    
    warnings = validate_config()
    if warnings:
        print("\n[Security Warnings]")
        for warning in warnings:
            print(f"  - {warning}")
        print("\nPlease create a .env file to set environment variables.")
        print("Reference: Copy the .env.example file to use.\n")

# Create directories and validate configuration when the project is run
create_directories()

# Print the configuration summary only when run as the main module
if __name__ == '__main__':
    print_config_summary()