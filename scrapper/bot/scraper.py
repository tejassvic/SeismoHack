"""
Web scraping module for the Scraper Bot

Handles HTTP requests, HTML parsing, and data extraction from
the Indian Seismological Department website using async operations.
"""

import aiohttp
import json
import time
from bs4 import BeautifulSoup
from .logger import get_logger

class EarthquakeScraper:
    """
    Scrapes earthquake data from the Indian Seismological Department website using async operations
    """
    
    def __init__(self, base_url="https://riseq.seismo.gov.in/riseq/earthquake", timeout=30):
        """
        Initialize the earthquake scraper
        
        Args:
            base_url (str): Base URL for earthquake data
            timeout (int): Request timeout in seconds
        """
        self.logger = get_logger('scraper')
        self.base_url = base_url
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.session = None
        
        # Set default headers to mimic a real browser
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    async def _get_session(self):
        """Get or create aiohttp session"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession(headers=self.headers, timeout=self.timeout)
        return self.session
    
    async def fetch_earthquake_data(self):
        """
        Fetch earthquake data from the website
        
        Returns:
            list: List of earthquake event dictionaries
        """
        try:
            self.logger.info(f"Fetching earthquake data from {self.base_url}")
            
            session = await self._get_session()
            async with session.get(self.base_url) as response:
                response.raise_for_status()
                html_content = await response.text()
            
            self.logger.info(f"Successfully fetched data (status: {response.status})")
            return self._parse_earthquake_data(html_content)
            
        except aiohttp.ClientError as e:
            self.logger.error(f"Error fetching data from website: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error during data fetching: {e}")
            raise
    
    def _parse_earthquake_data(self, html_content):
        """
        Parse HTML content and extract earthquake data
        
        Args:
            html_content (str): Raw HTML content
            
        Returns:
            list: List of earthquake event dictionaries
        """
        try:
            soup = BeautifulSoup(html_content, 'lxml')
            all_data = soup.select(".list-view-item.event_list")
            
            if not all_data:
                self.logger.warning("No earthquake data found on the page")
                return []
            
            earthquake_events = []
            for i, element in enumerate(all_data):
                try:
                    event_data = json.loads(element['data-json'])
                    if event_data['event_type'] != "Reviewed":
                        continue
                    earthquake_events.append(event_data)
                except (json.JSONDecodeError, KeyError) as e:
                    self.logger.warning(f"Error parsing event {i}: {e}")
                    continue
            
            self.logger.info(f"Successfully parsed {len(earthquake_events)} earthquake events")
            return earthquake_events
            
        except Exception as e:
            self.logger.error(f"Error parsing HTML content: {e}")
            raise
    
    async def get_event_count(self):
        """
        Get the number of earthquake events available
        
        Returns:
            int: Number of earthquake events
        """
        try:
            events = await self.fetch_earthquake_data()
            return len(events)
        except Exception as e:
            self.logger.error(f"Error getting event count: {e}")
            return 0
    
    async def test_connection(self):
        """
        Test connection to the earthquake data website
        
        Returns:
            dict: Connection test results
        """
        results = {
            'connected': False,
            'event_count': 0,
            'response_time': None,
            'error': None
        }
        
        try:
            start_time = time.time()
            
            session = await self._get_session()
            async with session.get(self.base_url) as response:
                response.raise_for_status()
                html_content = await response.text()
            
            results['response_time'] = time.time() - start_time
            results['connected'] = True
            
            # Try to get event count
            events = self._parse_earthquake_data(html_content)
            results['event_count'] = len(events)
            
        except aiohttp.ClientError as e:
            results['error'] = f"Request error: {e}"
        except Exception as e:
            results['error'] = f"Unexpected error: {e}"
        
        return results
    
    async def close(self):
        """Close the session"""
        if self.session and not self.session.closed:
            await self.session.close()
            self.logger.info("Scraper session closed") 