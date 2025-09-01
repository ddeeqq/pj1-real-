"""
Integrated Logging System Settings
"""
import os
import logging.config
from datetime import datetime

# Create log directory
LOG_DIR = "logs"
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# Logging settings
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'detailed': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s'
        },
        'simple': {
            'format': '%(asctime)s - %(levelname)s - %(message)s'
        }
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'level': 'INFO',
            'formatter': 'simple',
            'stream': 'ext://sys.stdout'
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'DEBUG',
            'formatter': 'detailed',
            'filename': f'{LOG_DIR}/app.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
            'encoding': 'utf-8'
        },
        'error_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'ERROR',
            'formatter': 'detailed',
            'filename': f'{LOG_DIR}/error.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 3,
            'encoding': 'utf-8'
        }
    },
    'loggers': {
        'crawlers': {
            'level': 'INFO',
            'handlers': ['console', 'file'],
            'propagate': False
        },
        'analyzers': {
            'level': 'INFO',
            'handlers': ['console', 'file'],
            'propagate': False
        },
        'database': {
            'level': 'WARNING',
            'handlers': ['console', 'file', 'error_file'],
            'propagate': False
        }
    },
    'root': {
        'level': 'INFO',
        'handlers': ['console', 'file']
    }
}

def setup_logging():
    """Initialize the logging system"""
    logging.config.dictConfig(LOGGING_CONFIG)
    
    # Record start log
    logger = logging.getLogger(__name__)
    logger.info(f"🚀 Logging system initialized - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"📁 Log file location: {os.path.abspath(LOG_DIR)}")
    return logger

def get_logger(name):
    """Return a logger for a specific module"""
    return logging.getLogger(name)

# Dedicated logger for each crawler
def get_crawler_logger(crawler_name):
    """Return a dedicated logger for a crawler"""
    return logging.getLogger(f'crawlers.{crawler_name}')

def get_analyzer_logger(analyzer_name):
    """Return a dedicated logger for an analyzer"""
    return logging.getLogger(f'analyzers.{analyzer_name}')

def get_database_logger():
    """Return a dedicated logger for the database"""
    return logging.getLogger('database')

# Logger for performance monitoring
class PerformanceLogger:
    """Context manager for performance measurement"""
    
    def __init__(self, logger, operation_name):
        self.logger = logger
        self.operation_name = operation_name
        self.start_time = None
    
    def __enter__(self):
        import time
        self.start_time = time.time()
        self.logger.info(f"⏱️ Starting {self.operation_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        import time
        duration = time.time() - self.start_time
        if exc_type is None:
            self.logger.info(f"✅ {self.operation_name} completed (Duration: {duration:.2f}s)")
        else:
            self.logger.error(f"❌ {self.operation_name} failed (Duration: {duration:.2f}s): {exc_val}")

# Automatically initialize the logging system when the settings are imported
if __name__ != '__main__':
    setup_logging()