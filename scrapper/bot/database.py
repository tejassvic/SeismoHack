"""
Database management module for the Scraper Bot

Handles PostgreSQL database connections, table creation, and data insertion
with proper error handling and connection management using async operations.
"""

import asyncpg
import os
import json
from dotenv import load_dotenv
from .logger import get_logger

from datetime import datetime
import pytz

# Load environment variables
load_dotenv()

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
        self.logger = get_logger('database')
        self.db_config = db_config or self._get_default_config()
        self.connection = None
    
    def _get_default_config(self):
        """Get default database configuration from environment variables"""
        return {
            'database': os.getenv('DB_NAME', 'earthquake_db'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', 'mysecret'),
            'host': os.getenv('DB_HOST', 'custom-postgres'),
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
            self.logger.info("Successfully connected to PostgreSQL database")
            return True
        except Exception as e:
            self.logger.error(f"Error connecting to PostgreSQL: {e}")
            return False
    
    async def disconnect(self):
        """Close database connection"""
        if self.connection:
            await self.connection.close()
            self.logger.info("Database connection closed")
    
    async def create_table_if_not_exists(self):
        """
        Create the earthquake_events table if it doesn't exist
        
        Returns:
            bool: True if table created/verified successfully
        """
        try:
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
                    empirical_radius_raw FLOAT,
                    empirical_radius_adj FLOAT,
                    strong_radius_raw FLOAT,
                    strong_radius_adj FLOAT,
                    max_radius_raw FLOAT,
                    max_radius_adj FLOAT,
                    empirical_area FLOAT,
                    strong_area FLOAT,
                    max_area FLOAT,
                    critical_structures TEXT[], -- Array of critical infrastructure IDs
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                )
            """)
            self.logger.info("Table earthquake_events created/verified successfully")
            
            # Create critical_infrastructures table
            await self.create_critical_infrastructures_table()
            
            # Add critical_structures column if it doesn't exist
            await self.add_critical_structures_column()
            
            # Create system_logs table if it doesn't exist
            await self.create_system_logs_table()
            
            return True
        except Exception as e:
            self.logger.error(f"Error creating table: {e}")
            return False
    
    async def create_critical_infrastructures_table(self):
        """
        Create the critical_infrastructures table if it doesn't exist
        
        Returns:
            bool: True if table created/verified successfully
        """
        try:
            await self.connection.execute("""
                CREATE TABLE IF NOT EXISTS critical_infrastructures (
                    id SERIAL PRIMARY KEY,
                    osm_id VARCHAR UNIQUE,
                    name TEXT,
                    category VARCHAR,
                    amenity_type VARCHAR,
                    latitude FLOAT,
                    longitude FLOAT,
                    distance_meters FLOAT,
                    geometry_type VARCHAR,
                    geometry_data TEXT, -- JSON string of geometry
                    tags JSONB, -- Store relevant OSM tags
                    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
                )
            """)
            self.logger.info("Table critical_infrastructures created/verified successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error creating critical_infrastructures table: {e}")
            return False
    
    async def add_critical_structures_column(self):
        """
        Add critical_structures column to earthquake_events table if it doesn't exist
        
        Returns:
            bool: True if column added/verified successfully
        """
        try:
            # Check if column exists
            column_exists = await self.connection.fetchval("""
                SELECT EXISTS (
                    SELECT 1 FROM information_schema.columns 
                    WHERE table_name = 'earthquake_events' 
                    AND column_name = 'critical_structures'
                );
            """)
            
            if not column_exists:
                # Add the column
                await self.connection.execute("""
                    ALTER TABLE earthquake_events 
                    ADD COLUMN critical_structures TEXT[]
                """)
                self.logger.info("Added critical_structures column to earthquake_events table")
            else:
                self.logger.info("critical_structures column already exists")
            
            return True
        except Exception as e:
            self.logger.error(f"Error adding critical_structures column: {e}")
            return False
    
    async def create_system_logs_table(self):
        """
        Create the system_logs table if it doesn't exist
        
        Returns:
            bool: True if table created/verified successfully
        """
        try:
            await self.connection.execute("""
                CREATE TABLE IF NOT EXISTS system_logs (
                    id SERIAL PRIMARY KEY,
                    date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
                    event_type VARCHAR CHECK (event_type IN ('Seismic Event', 'Map Update', 'Cap Alert')),
                    description TEXT
                )
            """)
            self.logger.info("Table system_logs created/verified successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error creating system_logs table: {e}")
            return False
    
    async def add_system_log(self, event_type, description):
        """
        Add a log entry to the system_logs table
        
        Args:
            event_type (str): Type of event ('Seismic Event' or 'Map Update')
            description (str): Description of the event
            
        Returns:
            bool: True if log entry added successfully
        """
        try:
            await self.connection.execute("""
                INSERT INTO system_logs (event_type, description)
                VALUES ($1, $2)
            """, event_type, description)
            
            self.logger.info(f"Added system log: {event_type} - {description}")
            return True
        except Exception as e:
            self.logger.error(f"Error adding system log: {e}")
            return False
    
    async def get_existing_event_ids(self):
        """
        Get all existing event IDs from the database
        
        Returns:
            set: Set of existing event IDs
        """
        try:
            rows = await self.connection.fetch("SELECT event_id FROM earthquake_events")
            return {row['event_id'] for row in rows}
        except Exception as e:
            self.logger.error(f"Error getting existing event IDs: {e}")
            return set()
    
    async def filter_new_events(self, rows):
        """
        Filter out events that already exist in the database
        
        Args:
            rows (list): List of earthquake data tuples
            
        Returns:
            list: Filtered list containing only new events
        """
        if not rows:
            return []
        
        try:
            # Get existing event IDs
            existing_ids = await self.get_existing_event_ids()
            
            # Filter out existing events
            new_events = []
            for row in rows:
                event_id = row[0]  # event_id is the first element
                if event_id not in existing_ids:
                    new_events.append(row)
            
            self.logger.info(f"Filtered {len(rows)} events to {len(new_events)} new events")
            return new_events
            
        except Exception as e:
            self.logger.error(f"Error filtering events: {e}")
            return []

    async def insert_earthquake_data(self, rows):
        """
        Insert earthquake data into the database
        
        Args:
            rows (list): List of earthquake data tuples
        
        Returns:
            bool: True if insertion successful
        """
        if not rows:
            self.logger.warning("No data to insert")
            return True
        
        try:
            # Filter out existing events
            new_events = await self.filter_new_events(rows)
            
            if not new_events:
                self.logger.info("No new events to insert")
                return True
            
            # Convert rows to list of tuples for asyncpg
            data = []
            for row in new_events:
                data.append((
                    row[0],  # event_id
                    row[1],  # event_name
                    row[2],  # origin_time
                    row[3],  # latitude
                    row[4],  # longitude
                    row[5],  # event_type
                    row[6],  # is_intensity
                    row[7],  # magnitude
                    row[8],  # depth_km
                    row[9],  # empirical_radius_raw
                    row[10], # empirical_radius_adj
                    row[11], # strong_radius_raw
                    row[12], # strong_radius_adj
                    row[13], # max_radius_raw
                    row[14], # max_radius_adj
                    row[15], # empirical_area
                    row[16], # strong_area
                    row[17]  # max_area
                ))
            
            # Insert only new events without ON CONFLICT clause
            await self.connection.executemany("""
                INSERT INTO earthquake_events (
                    event_id, event_name, origin_time, latitude, longitude,
                    event_type, is_intensity, magnitude, depth_km,
                    empirical_radius_raw, empirical_radius_adj,
                    strong_radius_raw, strong_radius_adj,
                    max_radius_raw, max_radius_adj,
                    empirical_area, strong_area, max_area
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17, $18)
            """, data)
            
            self.logger.info(f"Successfully inserted {len(new_events)} new earthquake events into database")
            return True
        except Exception as e:
            self.logger.error(f"Error inserting data into database: {e}")
            return False
    
    async def get_record_count(self):
        """
        Get total number of records in earthquake_events table
        
        Returns:
            int: Number of records
        """
        try:
            count = await self.connection.fetchval("SELECT COUNT(*) FROM earthquake_events")
            return count
        except Exception as e:
            self.logger.error(f"Error getting record count: {e}")
            return 0
    
    async def test_connection(self):
        """
        Test database connection and table structure
        
        Returns:
            dict: Connection test results
        """
        results = {
            'connected': False,
            'table_exists': False,
            'record_count': 0,
            'error': None
        }
        
        try:
            if not await self.connect():
                results['error'] = 'Failed to connect to database'
                return results
            
            results['connected'] = True
            
            # Check if table exists
            table_exists = await self.connection.fetchval("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = 'earthquake_events'
                );
            """)
            
            results['table_exists'] = table_exists
            
            if table_exists:
                results['record_count'] = await self.get_record_count()
            
        except Exception as e:
            results['error'] = str(e)
        finally:
            await self.disconnect()
        
        return results 

    async def get_insertion_statistics(self, rows):
        """
        Get statistics about event insertion (existing vs new)
        
        Args:
            rows (list): List of earthquake data tuples
            
        Returns:
            dict: Statistics about insertion process
        """
        if not rows:
            return {
                'total_events': 0,
                'existing_events': 0,
                'new_events': 0,
                'insertion_rate': 0.0
            }
        
        try:
            existing_ids = await self.get_existing_event_ids()
            total_events = len(rows)
            existing_events = sum(1 for row in rows if row[0] in existing_ids)
            new_events = total_events - existing_events
            insertion_rate = (new_events / total_events * 100) if total_events > 0 else 0
            
            return {
                'total_events': total_events,
                'existing_events': existing_events,
                'new_events': new_events,
                'insertion_rate': round(insertion_rate, 2)
            }
        except Exception as e:
            self.logger.error(f"Error getting insertion statistics: {e}")
            return {
                'total_events': len(rows),
                'existing_events': 0,
                'new_events': 0,
                'insertion_rate': 0.0
            } 

    async def insert_critical_infrastructure(self, infrastructure_list, region_name=None):
        """
        Insert critical infrastructure data into the database
        
        Args:
            infrastructure_list (list): List of infrastructure dictionaries
            region_name (str, optional): Name of the region for logging
            
        Returns:
            list: List of inserted infrastructure IDs
        """
        if not infrastructure_list:
            return []
        
        inserted_ids = []
        
        try:
            for infrastructure in infrastructure_list:
                # Convert geometry to JSON string
                geometry_data = self._geometry_to_json(infrastructure['geometry'])
                geometry_type = infrastructure['geometry'].geom_type if hasattr(infrastructure['geometry'], 'geom_type') else 'Point'
                
                # Convert tags to JSON string for JSONB field
                tags_json = json.dumps(infrastructure['tags']) if infrastructure['tags'] else None
                
                # Prepare parameters for insertion
                params = [
                    infrastructure['osm_id'],
                    infrastructure['name'],
                    infrastructure['category'],
                    infrastructure['amenity_type'],
                    infrastructure['latitude'],
                    infrastructure['longitude'],
                    infrastructure['distance_meters'],
                    geometry_type,
                    geometry_data,
                    tags_json
                ]
                
                # Insert infrastructure using execute instead of fetchval
                await self.connection.execute("""
                    INSERT INTO critical_infrastructures (
                        osm_id, name, category, amenity_type, latitude, longitude,
                        distance_meters, geometry_type, geometry_data, tags
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    ON CONFLICT (osm_id) DO UPDATE SET
                        name = EXCLUDED.name,
                        category = EXCLUDED.category,
                        amenity_type = EXCLUDED.amenity_type,
                        latitude = EXCLUDED.latitude,
                        longitude = EXCLUDED.longitude,
                        distance_meters = EXCLUDED.distance_meters,
                        geometry_type = EXCLUDED.geometry_type,
                        geometry_data = EXCLUDED.geometry_data,
                        tags = EXCLUDED.tags
                """, *params)
                
                # Get the ID separately
                infrastructure_id = await self.connection.fetchval(
                    "SELECT id FROM critical_infrastructures WHERE osm_id = $1",
                    infrastructure['osm_id']
                )
                
                inserted_ids.append(infrastructure_id)
            
            self.logger.info(f"Inserted {len(inserted_ids)} critical infrastructure items")
            
            # Log map update if infrastructure was inserted
            if inserted_ids:
                try:
                    # Use region name if provided, otherwise use coordinates
                    if region_name:
                        region = region_name
                    else:
                        # Get coordinates from first infrastructure item for region
                        first_item = infrastructure_list[0]
                        region = f"{first_item['latitude']:.4f}, {first_item['longitude']:.4f}"
                    
                    description = f"Map updated with {len(inserted_ids)} infrastructure items for {region}"
                    await self.add_system_log('Map Update', description)
                except Exception as e:
                    self.logger.warning(f"Failed to log map update: {e}")
            
            return inserted_ids
            
        except Exception as e:
            self.logger.error(f"Error inserting critical infrastructure: {e}")
            return []
    
    def _geometry_to_json(self, geometry):
        """
        Convert geometry object to JSON string
        
        Args:
            geometry: Shapely geometry object
            
        Returns:
            str: JSON string representation
        """
        try:
            import json
            from shapely.geometry import mapping
            
            if geometry is None:
                return None
            
            # Convert to GeoJSON format
            geojson = mapping(geometry)
            return json.dumps(geojson)
            
        except Exception as e:
            self.logger.error(f"Error converting geometry to JSON: {e}")
            return None
    
    async def link_infrastructure_to_earthquake(self, event_id, infrastructure_ids):
        """
        Link critical infrastructure to an earthquake event
        
        Args:
            event_id (str): Earthquake event ID
            infrastructure_ids (list): List of infrastructure IDs to link
            
        Returns:
            bool: True if linking successful
        """
        try:
            # Convert list to PostgreSQL array format
            infrastructure_array = list(map(str, infrastructure_ids))
            
            await self.connection.execute("""
                UPDATE earthquake_events 
                SET critical_structures = $1
                WHERE event_id = $2
            """, infrastructure_array, event_id)
            
            self.logger.info(f"Linked {len(infrastructure_ids)} infrastructure items to earthquake {event_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error linking infrastructure to earthquake {event_id}: {e}")
            return False
    
    async def get_infrastructure_for_earthquake(self, event_id):
        """
        Get critical infrastructure linked to an earthquake event
        
        Args:
            event_id (str): Earthquake event ID
            
        Returns:
            list: List of infrastructure dictionaries
        """
        try:
            rows = await self.connection.fetch("""
                SELECT ci.* 
                FROM critical_infrastructures ci
                JOIN earthquake_events ee ON ci.id = ANY(ee.critical_structures)
                WHERE ee.event_id = $1
                ORDER BY ci.distance_meters
            """, event_id)
            
            infrastructure_list = []
            for row in rows:
                infrastructure_list.append({
                    'id': row['id'],
                    'osm_id': row['osm_id'],
                    'name': row['name'],
                    'category': row['category'],
                    'amenity_type': row['amenity_type'],
                    'latitude': row['latitude'],
                    'longitude': row['longitude'],
                    'distance_meters': row['distance_meters'],
                    'geometry_type': row['geometry_type'],
                    'tags': row['tags']
                })
            
            return infrastructure_list
            
        except Exception as e:
            self.logger.error(f"Error getting infrastructure for earthquake {event_id}: {e}")
            return [] 