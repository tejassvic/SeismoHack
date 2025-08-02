"""
Scraper Bot Module

A modular earthquake data scraper that collects earthquake information
from the Indian Seismological Department and stores it in PostgreSQL.
Uses async operations for improved performance and scalability.

Main components:
- DatabaseManager: Handles async PostgreSQL connections and operations
- EarthquakeScraper: Scrapes earthquake data from the website using async HTTP requests
- DataProcessor: Processes and calculates derived earthquake values
- Logger: Centralized logging functionality
- ScraperBot: Main orchestrator for async scraping operations
"""

from .database import DatabaseManager
from .scraper import EarthquakeScraper
from .processor import DataProcessor
from .logger import setup_logger
from .bot import ScraperBot

__version__ = "2.0.0"
__author__ = "Scraper Bot Team"

__all__ = [
    'DatabaseManager',
    'EarthquakeScraper', 
    'DataProcessor',
    'setup_logger',
    'ScraperBot'
] 