"""
Data processing module for the Scraper Bot

Handles earthquake data processing, calculations, and transformations
including radius calculations, depth corrections, area computations,
and critical infrastructure analysis.
"""
from datetime import datetime
import pytz

import math
from .logger import get_logger
from .osm import OSMInfrastructureFinder

class DataProcessor:
    """
    Processes earthquake data and calculates derived values
    """
    
    def __init__(self, db_manager=None):
        """Initialize the data processor"""
        self.logger = get_logger('processor')
        self.osm_finder = OSMInfrastructureFinder()
        self.db_manager = db_manager
    
    def calculate_area(self, radius):
        """
        Calculate area of a circle given radius
        
        Args:
            radius (float): Radius value
            
        Returns:
            float: Area of the circle
        """
        return math.pi * radius ** 2
    
    def calculate_radii(self, magnitude, depth):
        """
        Calculate empirical, strong, and maximum radii based on magnitude and depth
        
        Args:
            magnitude (float): Earthquake magnitude
            depth (float): Earthquake depth in kilometers
            
        Returns:
            dict: Dictionary containing calculated radii and areas
        """
        try:
            # Calculate raw radii using empirical formulas
            empirical_radius_raw = 10 ** (0.43 * magnitude - 1.55)
            strong_radius_raw = 10 ** ((magnitude - 5) / 2)
            max_radius_raw = 10 ** (magnitude - 3)
            
            # Apply depth correction
            depth_correction = math.sqrt(70 / (depth + 10))
            
            # Calculate adjusted radii
            empirical_radius_adj = empirical_radius_raw * depth_correction
            strong_radius_adj = strong_radius_raw * depth_correction
            max_radius_adj = max_radius_raw * depth_correction
            
            # Calculate areas
            empirical_area = self.calculate_area(empirical_radius_adj)
            strong_area = self.calculate_area(strong_radius_adj)
            max_area = self.calculate_area(max_radius_adj)
            
            return {
                'empirical_radius_raw': round(empirical_radius_raw, 2),
                'empirical_radius_adj': round(empirical_radius_adj, 2),
                'strong_radius_raw': round(strong_radius_raw, 2),
                'strong_radius_adj': round(strong_radius_adj, 2),
                'max_radius_raw': round(max_radius_raw, 2),
                'max_radius_adj': round(max_radius_adj, 2),
                'empirical_area': round(empirical_area, 2),
                'strong_area': round(strong_area, 2),
                'max_area': round(max_area, 2)
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating radii for magnitude {magnitude}, depth {depth}: {e}")
            raise
    
    def parse_magnitude_depth(self, magnitude_depth_str):
        """
        Parse magnitude and depth from string format
        
        Args:
            magnitude_depth_str (str): String containing magnitude and depth info
            
        Returns:
            tuple: (magnitude, depth) as floats
        """
        try:
            parts = magnitude_depth_str.split(',')
            if len(parts) != 2:
                raise ValueError(f"Invalid magnitude_depth format: {magnitude_depth_str}")
            
            magnitude_str = parts[0].split(':')[1].strip()
            depth_str = parts[1].split(':')[1].strip()
            
            magnitude = float(magnitude_str)
            depth = float(depth_str.replace('km', ''))
            
            return magnitude, depth
            
        except (ValueError, IndexError) as e:
            self.logger.error(f"Error parsing magnitude_depth string '{magnitude_depth_str}': {e}")
            raise
    
    def parse_coordinates(self, lat_long_str):
        """
        Parse latitude and longitude from string format
        
        Args:
            lat_long_str (str): String containing latitude and longitude
            
        Returns:
            tuple: (latitude, longitude) as floats
        """
        try:
            parts = lat_long_str.split(',')
            if len(parts) != 2:
                raise ValueError(f"Invalid lat_long format: {lat_long_str}")
            
            latitude = float(parts[0].strip())
            longitude = float(parts[1].strip())
            
            return latitude, longitude
            
        except (ValueError, IndexError) as e:
            self.logger.error(f"Error parsing coordinates string '{lat_long_str}': {e}")
            raise
    
    async def find_critical_infrastructure(self, latitude, longitude, max_radius_adj):
        """
        Find critical infrastructure near earthquake location
        
        Args:
            latitude (float): Earthquake latitude
            longitude (float): Earthquake longitude
            max_radius_adj (float): Calculated maximum radius (adjusted) in km
            
        Returns:
            list: List of critical infrastructure dictionaries
        """
        try:
            # Convert radius from km to meters for OSM search
            search_radius = int(max_radius_adj * 1000)  # Convert km to meters
            
            self.logger.info(f"Searching for critical infrastructure near ({latitude}, {longitude}) within {search_radius}m radius (calculated max_radius_adj: {max_radius_adj}km)")
            
            # Find critical infrastructure
            infrastructure_list = self.osm_finder.get_critical_infrastructure(
                latitude, longitude, search_radius
            )
            
            # Get summary statistics
            summary = self.osm_finder.get_infrastructure_summary(infrastructure_list)
            self.logger.info(f"Found {summary['total_count']} critical infrastructure items: {summary['categories']}")
            
            return infrastructure_list
            
        except Exception as e:
            self.logger.error(f"Error finding critical infrastructure: {e}")
            return []
    
    async def process_earthquake_event(self, event):
        """
        Process a single earthquake event and calculate all derived values
        
        Args:
            event (dict): Raw earthquake event data
            
        Returns:
            tuple: Processed earthquake data tuple for database insertion
        """
        try:
            # Extract basic event information
            event_id = event['event_id']
            event_name = event['event_name']
            origin_time = event['origin_time']
            event_type = event['event_type']
            is_intensity = event['is_intensity']
            
            # Parse magnitude and depth
            magnitude, depth = self.parse_magnitude_depth(event['magnitude_depth'])
            
            # Parse coordinates
            latitude, longitude = self.parse_coordinates(event['lat_long'])
            
            # Calculate radii and areas
            calculations = self.calculate_radii(magnitude, depth)
            
            # Time stamp change
            # origin_time = origin_time
            dt_naive = datetime.strptime(origin_time.replace(' IST', ''), "%Y-%m-%d %H:%M:%S").astimezone(tz=None).replace(tzinfo=None)
            dt_with_tz = pytz.timezone('Asia/Kolkata').localize(dt_naive)

            # Create database row tuple
            row = (
                event_id,
                event_name,
                dt_with_tz,
                latitude,
                longitude,
                event_type,
                is_intensity,
                magnitude,
                depth,
                calculations['empirical_radius_raw'],
                calculations['empirical_radius_adj'],
                calculations['strong_radius_raw'],
                calculations['strong_radius_adj'],
                calculations['max_radius_raw'],
                calculations['max_radius_adj'],
                calculations['empirical_area'],
                calculations['strong_area'],
                calculations['max_area']
            )
            
            # Log seismic event if database manager is available
            if self.db_manager:
                try:
                    description = f"Magnitude {magnitude} earthquake detected in {event_name.split('-')[1].strip()}"
                    await self.db_manager.add_system_log('Seismic Event', description)
                except Exception as e:
                    self.logger.warning(f"Failed to log seismic event: {e}")
            
            return row
            
        except Exception as e:
            self.logger.error(f"Error processing earthquake event {event.get('event_id', 'unknown')}: {e}")
            raise
    
    async def process_earthquake_data(self, events):
        """
        Process multiple earthquake events
        
        Args:
            events (list): List of raw earthquake event dictionaries
            
        Returns:
            list: List of processed earthquake data tuples
        """
        processed_rows = []
        error_count = 0
        
        for i, event in enumerate(events):
            try:
                row = await self.process_earthquake_event(event)
                processed_rows.append(row)
                
            except Exception as e:
                error_count += 1
                self.logger.warning(f"Error processing event {i} (ID: {event.get('event_id', 'unknown')}): {e}")
                continue
        
        self.logger.info(f"Successfully processed {len(processed_rows)} out of {len(events)} earthquake events")
        if error_count > 0:
            self.logger.warning(f"Failed to process {error_count} events")
        
        return processed_rows
    
    async def process_earthquake_with_infrastructure(self, event):
        """
        Process earthquake event and find critical infrastructure
        
        Args:
            event (dict): Raw earthquake event data
            
        Returns:
            tuple: (processed_row, infrastructure_list)
        """
        try:
            # Process the earthquake event
            processed_row = await self.process_earthquake_event(event)
            
            # Extract coordinates and max_radius_adj for infrastructure search
            latitude = processed_row[3]  # latitude
            longitude = processed_row[4]  # longitude
            max_radius_adj = processed_row[14]  # max_radius_adj
            
            # Find critical infrastructure using calculated max_radius_adj
            infrastructure_list = await self.find_critical_infrastructure(latitude, longitude, max_radius_adj)
            
            return processed_row, infrastructure_list
            
        except Exception as e:
            self.logger.error(f"Error processing earthquake with infrastructure: {e}")
            raise
    
    def validate_event_data(self, event):
        """
        Validate earthquake event data structure
        
        Args:
            event (dict): Earthquake event data
            
        Returns:
            bool: True if valid, False otherwise
        """
        required_fields = [
            'event_id', 'event_name', 'origin_time', 'magnitude_depth',
            'lat_long', 'event_type', 'is_intensity'
        ]
        
        for field in required_fields:
            if field not in event:
                self.logger.warning(f"Missing required field '{field}' in event data")
                return False
        
        return True
    
    async def get_statistics(self, events):
        """
        Calculate statistics for earthquake events
        
        Args:
            events (list): List of earthquake event dictionaries
            
        Returns:
            dict: Statistics dictionary
        """
        if not events:
            return {
                'total_events': 0,
                'magnitude_range': (0, 0),
                'depth_range': (0, 0),
                'event_types': {},
                'avg_magnitude': 0,
                'avg_depth': 0
            }
        
        magnitudes = []
        depths = []
        event_types = {}
        
        for event in events:
            try:
                magnitude, depth = self.parse_magnitude_depth(event['magnitude_depth'])
                magnitudes.append(magnitude)
                depths.append(depth)
                
                event_type = event['event_type']
                event_types[event_type] = event_types.get(event_type, 0) + 1
                
            except Exception:
                continue
        
        return {
            'total_events': len(events),
            'magnitude_range': (min(magnitudes), max(magnitudes)) if magnitudes else (0, 0),
            'depth_range': (min(depths), max(depths)) if depths else (0, 0),
            'event_types': event_types,
            'avg_magnitude': sum(magnitudes) / len(magnitudes) if magnitudes else 0,
            'avg_depth': sum(depths) / len(depths) if depths else 0
        } 