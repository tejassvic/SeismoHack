"""
Logging module for the Scraper Bot

Provides centralized logging functionality with configurable output
to both console and file with different log levels and formats.
"""

import logging
import os
from datetime import datetime


def setup_logger(name, log_level=logging.INFO, log_file=None):
    # log_level = logging.WARNING
    """
    Set up a logger with console and file handlers
    
    Args:
        name (str): Logger name
        log_level: Logging level (default: INFO)
        log_file (str): Log file path (optional)
        
    Returns:
        logging.Logger: Configured logger instance
    """
    # Create logs directory if it doesn't exist
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
    else:
        os.makedirs('logs', exist_ok=True)
        log_file = f'logs/scraper_bot_{datetime.now().strftime("%Y%m%d")}.log'
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(log_level)
    
    # Clear existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Create formatters
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(log_level)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    return logger

def get_logger(name):
    """
    Get an existing logger by name
    
    Args:
        name (str): Logger name
        
    Returns:
        logging.Logger: Logger instance
    """
    return logging.getLogger(name) 