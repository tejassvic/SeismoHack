"""
Configuration file for the Earthquake Scraper Bot

This file contains all configurable settings for the bot,
including database, scraper, and processing configurations.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database Configuration
DATABASE_CONFIG = {
    'database': os.getenv('DB_NAME', 'earthquake_db'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'mysecret'),
    'host': os.getenv('DB_HOST', 'custom-postgres'),
    'port': int(os.getenv('DB_PORT', '5432'))
}

# Scraper Configuration
SCRAPER_CONFIG = {
    'base_url': os.getenv('SCRAPER_URL', 'https://riseq.seismo.gov.in/riseq/earthquake'),
    'timeout': int(os.getenv('SCRAPER_TIMEOUT', '30')),
    'user_agent': os.getenv('SCRAPER_USER_AGENT', 
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
}

# Logging Configuration
LOGGING_CONFIG = {
    'level': os.getenv('LOG_LEVEL', 'INFO'),
    'log_dir': os.getenv('LOG_DIR', 'logs'),
    'log_format': os.getenv('LOG_FORMAT', 
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'),
    'date_format': os.getenv('LOG_DATE_FORMAT', '%Y-%m-%d %H:%M:%S')
}

# Processing Configuration
PROCESSING_CONFIG = {
    'max_retries': int(os.getenv('MAX_RETRIES', '3')),
    'retry_delay': int(os.getenv('RETRY_DELAY', '60')),
    'batch_size': int(os.getenv('BATCH_SIZE', '100')),
    'enable_validation': os.getenv('ENABLE_VALIDATION', 'true').lower() == 'true'
}

# Mathematical Constants
MATH_CONSTANTS = {
    'empirical_formula_a': 0.43,
    'empirical_formula_b': -1.55,
    'strong_formula_divisor': 2,
    'strong_formula_subtractor': 5,
    'max_formula_subtractor': 3,
    'depth_correction_numerator': 70,
    'depth_correction_addend': 10
}

# Feature Flags
FEATURES = {
    'enable_retry_logic': os.getenv('ENABLE_RETRY', 'true').lower() == 'true',
    'enable_statistics': os.getenv('ENABLE_STATS', 'true').lower() == 'true',
    'enable_connection_testing': os.getenv('ENABLE_CONNECTION_TEST', 'true').lower() == 'true',
    'enable_verbose_logging': os.getenv('ENABLE_VERBOSE', 'false').lower() == 'true'
}

# Performance Settings
PERFORMANCE = {
    'connection_pool_size': int(os.getenv('CONNECTION_POOL_SIZE', '5')),
    'request_timeout': int(os.getenv('REQUEST_TIMEOUT', '30')),
    'max_concurrent_requests': int(os.getenv('MAX_CONCURRENT_REQUESTS', '1')),
    'enable_compression': os.getenv('ENABLE_COMPRESSION', 'true').lower() == 'true'
}

# Monitoring Configuration
MONITORING = {
    'enable_health_checks': os.getenv('ENABLE_HEALTH_CHECKS', 'true').lower() == 'true',
    'health_check_interval': int(os.getenv('HEALTH_CHECK_INTERVAL', '300')),  # 5 minutes
    'enable_metrics': os.getenv('ENABLE_METRICS', 'false').lower() == 'true',
    'metrics_export_interval': int(os.getenv('METRICS_EXPORT_INTERVAL', '60'))
}

def get_config():
    """
    Get complete configuration dictionary
    
    Returns:
        dict: Complete configuration dictionary
    """
    return {
        'database': DATABASE_CONFIG,
        'scraper': SCRAPER_CONFIG,
        'logging': LOGGING_CONFIG,
        'processing': PROCESSING_CONFIG,
        'math_constants': MATH_CONSTANTS,
        'features': FEATURES,
        'performance': PERFORMANCE,
        'monitoring': MONITORING
    }

def validate_config():
    """
    Validate configuration settings
    
    Returns:
        tuple: (is_valid, errors)
    """
    errors = []
    
    # Validate database config
    if not DATABASE_CONFIG['dbname']:
        errors.append("Database name is required")
    if not DATABASE_CONFIG['user']:
        errors.append("Database user is required")
    
    # Validate scraper config
    if not SCRAPER_CONFIG['base_url']:
        errors.append("Scraper base URL is required")
    if SCRAPER_CONFIG['timeout'] <= 0:
        errors.append("Scraper timeout must be positive")
    
    # Validate processing config
    if PROCESSING_CONFIG['max_retries'] < 0:
        errors.append("Max retries cannot be negative")
    if PROCESSING_CONFIG['retry_delay'] < 0:
        errors.append("Retry delay cannot be negative")
    
    return len(errors) == 0, errors 