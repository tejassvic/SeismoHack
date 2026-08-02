"""
Database management module for the Scraper Bot

Handles PostgreSQL database connections, table creation, and data insertion
with proper error handling and connection management using async operations.
"""

import asyncpg
import json
import os

from logger import get_logger

logger = get_logger('database')


class DatabaseManager:
    """
    Manages PostgreSQL database operations for earthquake data using async operations
    """
    
    def __init__(self, db_config=None):
        """
        Initialize database manager
        
        Args:
            db_config (dict): Database configuration dictionary
        """
        self.db_config = db_config or self._get_default_config()
        self.connection = None
    
    def _get_default_config(self):
        """Get default database configuration from environment variables"""
        return {
            'database': os.getenv('DB_NAME', 'earthquake_db'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', 'mysecret'),
            'host': os.getenv('DB_HOST', '127.0.0.1'),
            'port': int(os.getenv('DB_PORT', '5432'))
        }

    async def connect(self):
        """
        Establish connection to PostgreSQL database
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            self.connection = await asyncpg.connect(**self.db_config)
            return True
        except Exception as e:
            logger.error(f"Error connecting to PostgreSQL: {e}")
            return False
    
    async def disconnect(self):
        """Close database connection"""
        if self.connection:
            await self.connection.close()
    
    async def create_table_if_not_exists(self):
        """
        Create the earthquake_events table if it doesn't exist
        
        Returns:
            bool: True if table created/verified successfully
        """
        try:
            # Create earthquake_events table
            await self.connection.execute("""
                CREATE TABLE IF NOT EXISTS earthquake_events (
                    event_id VARCHAR PRIMARY KEY,
                    event_name TEXT,
                    origin_time TIMESTAMPTZ,
                    latitude FLOAT,
                    longitude FLOAT,
                    event_type VARCHAR,
                    is_intensity BOOLEAN,
                    magnitude FLOAT,
                    depth_km FLOAT,
                    empirical_radius_adj FLOAT,
                    strong_radius_adj FLOAT,
                    max_radius_adj FLOAT,
                    empirical_area FLOAT,
                    strong_area FLOAT,
                    max_area FLOAT,
                    critical_structures TEXT[],
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create critical_infrastructures table
            await self.connection.execute("""
                CREATE TABLE IF NOT EXISTS critical_infrastructures (
                    id SERIAL PRIMARY KEY,
                    osm_id VARCHAR UNIQUE,
                    name TEXT,
                    category VARCHAR,
                    amenity_type VARCHAR,
                    latitude FLOAT,
                    longitude FLOAT,
                    geometry_type VARCHAR,
                    geometry_data TEXT,
                    tags JSONB,
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create system_logs table
            await self.connection.execute("""
                CREATE TABLE IF NOT EXISTS system_logs (
                    id SERIAL PRIMARY KEY,
                    date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                    event_type VARCHAR CHECK (event_type IN ('Seismic Event', 'Map Update', 'Cap Alert')),
                    description TEXT
                )
            """)
            
            return True
        except Exception as e:
            logger.error(f"Error creating table: {e}")
            return False

    async def add_system_log(self, event_type, description):
        """
        Add a log entry to the system_logs table
        
        Args:
            event_type (str): Type of event ('Seismic Event' or 'Map Update' or 'Cap Alert')
            description (str): Description of the event
            
        Returns:
            bool: True if log entry added successfully
        """
        try:
            await self.connection.execute("""
                INSERT INTO system_logs (event_type, description)
                VALUES ($1, $2)
            """, event_type, description)

            logger.info(f"Added system log: {event_type} - {description}")
            return True
        except Exception as e:
            logger.error(f"Error adding system log: {e}")
            return False

    async def get_earthquake_events(self, page: int = 1, page_size: int = 10):
        """
        Get earthquake events with pagination
        
        Args:
            page (int): Page number (1-based)
            page_size (int): Number of items per page
            
        Returns:
            dict: Dictionary containing events and pagination info
        """
        try:
            # Calculate offset
            offset = (page - 1) * page_size
            
            # Get total count
            total_count = await self.connection.fetchval("SELECT COUNT(*) FROM earthquake_events")
            
            # Get events with pagination
            events = await self.connection.fetch("""
                SELECT 
                    event_id, event_name, origin_time, latitude, longitude,
                    event_type, magnitude, depth_km,
                    empirical_radius_adj, strong_radius_adj,
                    max_radius_adj, empirical_area, 
                    strong_area, max_area,
                    critical_structures, created_at
                FROM earthquake_events
                ORDER BY origin_time DESC
                LIMIT $1 OFFSET $2
            """, page_size, offset)
            
            # Convert to list of dictionaries
            events_list = []
            for event in events:
                event_dict = dict(event)

                # Get critical infrastructure for this event
                # critical_structures is a text[] column, so asyncpg returns a list of JSON strings
                raw = event_dict['critical_structures']
                if raw:
                    critical_structures = [json.loads(s) if isinstance(s, str) else s for s in raw]
                else:
                    critical_structures = []
                if critical_structures and len(critical_structures) > 0:
                    osm_ids = [event['osm_id'] for event in critical_structures]
                    infrastructure = await self.get_infrastructure_for_earthquake(osm_ids)
                    urgency_order = {
                        "High": 0,
                        "Medium": 1,
                        "Low": 2
                    }
                    infra_index = {item['osm_id']: item for item in infrastructure}
                    merged_structures = [
                        {**item, **infra_index.get(item['osm_id'], {})}
                        for item in critical_structures
                    ]
                    sorted_data = sorted(
                        merged_structures,
                        key=lambda x: urgency_order.get(x["urgency"], 99)
                    )
                    event_dict['critical_infrastructure'] = sorted_data
                else:
                    event_dict['critical_infrastructure'] = []
            
                events_list.append(event_dict)

            return {
                'events': events_list,
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': total_count,
                    'total_pages': (total_count + page_size - 1) // page_size
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting earthquake events: {e}")
            return {
                'events': [],
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': 0,
                    'total_pages': 0
                }
            }


    async def get_infrastructure_for_earthquake(self, osm_ids: list[str]):
        """
        Get critical infrastructure matching the given OSM IDs.

        Args:
            osm_ids (list): List of OSM IDs (strings)

        Returns:
            list: List of infrastructure dictionaries
        """
        try:
            if not osm_ids:
                return []

            # Query critical_infrastructures for matching osm_ids
            rows = await self.connection.fetch("""
                SELECT * FROM critical_infrastructures
                WHERE osm_id = ANY($1::text[])
            """, osm_ids)

            infrastructure_list = []
            for row in rows:
                tags = row['tags']
                if isinstance(tags, str):
                    try:
                        tags = json.loads(tags)
                    except (json.JSONDecodeError, TypeError):
                        tags = {}
                elif tags is None:
                    tags = {}

                infrastructure_item = {
                    'id': row['id'],
                    'osm_id': row['osm_id'],
                    'name': row['name'],
                    'category': row['category'],
                    'amenity_type': row['amenity_type'],
                    'latitude': row['latitude'],
                    'longitude': row['longitude'],
                    'geometry_type': row['geometry_type'],
                    'tags': tags
                }
                infrastructure_list.append(infrastructure_item)

            return infrastructure_list

        except Exception as e:
            logger.error(f"Error getting infrastructure for OSM IDs {osm_ids}: {e}")
            return []



    async def get_system_logs(self, page: int = 1, page_size: int = 10):
        """
        Get system logs with pagination
        
        Args:
            page (int): Page number (1-based)
            page_size (int): Number of items per page
            
        Returns:
            dict: Dictionary containing logs and pagination info
        """
        try:
            # Calculate offset
            offset = (page - 1) * page_size
            
            # Get total count
            total_count = await self.connection.fetchval("SELECT COUNT(*) FROM system_logs")
            seismic_event_count = await self.connection.fetchval("SELECT COUNT(*) FROM system_logs WHERE event_type = 'Seismic Event'")
            map_update_count = await self.connection.fetchval("SELECT COUNT(*) FROM system_logs WHERE event_type = 'Map Update'")
            cap_alert_count = await self.connection.fetchval("SELECT COUNT(*) FROM system_logs WHERE event_type = 'Cap Alert'")
            
            # Get logs with pagination
            logs = await self.connection.fetch("""
                SELECT id, date, event_type, description
                FROM system_logs
                ORDER BY date DESC
                LIMIT $1 OFFSET $2
            """, page_size, offset)
            
            # Convert to list of dictionaries
            logs_list = [dict(log) for log in logs]
            
            return {
                'logs': logs_list,
                'stats': {
                    'total_logs': total_count,
                    'seismic_event_count': seismic_event_count,
                    'map_update_count': map_update_count,
                    'cap_alert_count': cap_alert_count
                },
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': total_count,
                    'total_pages': (total_count + page_size - 1) // page_size
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting system logs: {e}")
            return {
                'logs': [],
                'pagination': {
                    'page': page,
                    'page_size': page_size,
                    'total_count': 0,
                    'total_pages': 0
                }
            } 