"""
OpenStreetMap (OSM) integration module for the Scraper Bot

Handles finding nearby critical infrastructure like hospitals, schools, 
government buildings, etc. using OSMnx and OpenStreetMap data.
"""

import osmnx as ox
import pandas as pd
from shapely.geometry import Point, Polygon
from .logger import get_logger

class OSMInfrastructureFinder:
    """
    Finds critical infrastructure near earthquake locations using OpenStreetMap data
    """
    
    def __init__(self, default_radius=2000):
        """
        Initialize the OSM infrastructure finder
        
        Args:
            default_radius (int): Default search radius in meters
        """
        self.logger = get_logger('osm_finder')
        self.default_radius = default_radius
        
        # Define critical infrastructure tags to search for
        self.critical_tags = {
            'hospital': ['hospital', 'clinic', 'emergency_ward'],
            'school': ['school', 'university', 'college'],
            'government': ['government', 'police', 'fire_station'],
            'transport': ['airport', 'railway_station', 'bus_station'],
            'utilities': ['power_station', 'water_treatment', 'gas_station'],
            'emergency': ['emergency_phone', 'shelter', 'refuge']
        }
        
        # Define tags for amenity search
        self.tags = {
            "amenity": [
                "hospital",
                "clinic", 
                "school",
                "university",
                "college",
                "police",
                "fire_station",
                "government",
                "airport",
                "railway_station",
                "bus_station",
                "power_station",
                "water_treatment",
                "gas_station",
                "emergency_phone",
                "shelter",
                "refuge"
            ]
        }
    
    def get_amenities(self, lat, lon, radius=None, tags=None):
        """
        Get amenities near a specific location
        
        Args:
            lat (float): Latitude
            lon (float): Longitude
            radius (int): Search radius in meters (default: self.default_radius)
            tags (dict): Tags dictionary for OSM search (default: self.tags)
            
        Returns:
            pandas.DataFrame: GeoDataFrame with found amenities
        """
        try:
            radius = radius or self.default_radius
            
            # Limit radius to prevent very large queries
            max_radius = 50000  # 50km max
            if radius > max_radius:
                self.logger.warning(f"Radius {radius}m exceeds maximum {max_radius}m, limiting to {max_radius}m")
                radius = max_radius
            
            # Use self.tags if no tags provided
            if tags is None:
                tags = self.tags
            
            self.logger.info(f"Searching for amenities at ({lat}, {lon}) within {radius}m radius")
            
            # Use features_from_point for OSMnx v2+
            gdf = ox.features_from_point(
                (lat, lon),
                tags=tags,
                dist=radius
            )
            
            if gdf.empty:
                self.logger.warning(f"No amenities found at ({lat}, {lon}) within {radius}m")
                return pd.DataFrame()
            
            self.logger.info(f"Found {len(gdf)} amenities near ({lat}, {lon})")
            return gdf
            
        except Exception as e:
            if "No matching features" in str(e):
                self.logger.info(f"No amenities found at ({lat}, {lon}) within {radius}m - this is normal for remote areas")
            else:
                self.logger.error(f"Error getting amenities at ({lat}, {lon}): {e}")
            return pd.DataFrame()
    
    def get_critical_infrastructure(self, lat, lon, radius=None):
        """
        Get critical infrastructure near earthquake location
        
        Args:
            lat (float): Latitude of earthquake
            lon (float): Longitude of earthquake
            radius (int): Search radius in meters
            
        Returns:
            list: List of critical infrastructure dictionaries
        """
        try:
            radius = radius or self.default_radius
            infrastructure_list = []
            
            # Get all amenities using the unified tags approach
            self.logger.info(f"Searching for critical infrastructure...")
            
            gdf = self.get_amenities(lat, lon, radius)
            
            if not gdf.empty:
                for idx, row in gdf.iterrows():
                    # Determine category based on amenity type
                    amenity_type = row.get('amenity', 'unknown')
                    category = self._determine_category(amenity_type)
                    
                    # Extract OSM ID properly
                    osmid = row.get('osmid', idx)
                    if isinstance(osmid, tuple):
                        # OSM ID is a tuple like ('node', 123456), extract the ID part
                        osm_id_str = f"{osmid[0]}_{osmid[1]}"
                    else:
                        osm_id_str = str(osmid)
                    
                    # Handle name field properly (convert nan to None)
                    name = row.get('name')
                    if pd.isna(name):
                        name = f'Unknown {category}'
                    
                    # Extract coordinates based on geometry type
                    coords = self._extract_coordinates(row.geometry, lat, lon)

                    distance_meters = self._calculate_distance(lat, lon, coords['latitude'], coords['longitude'])
                    print("distance", distance_meters)
                    infrastructure = {
                        'osm_id': osm_id_str,
                        'name': name,
                        'category': category,
                        'amenity_type': amenity_type,
                        'latitude': coords['latitude'],
                        'longitude': coords['longitude'],
                        'geometry': row.geometry,
                        'distance_meters': distance_meters,
                        'distance_km': distance_meters / 1000,
                        'tags': self._extract_relevant_tags(row)
                    }
                    infrastructure_list.append(infrastructure)
            
            self.logger.info(f"Found {len(infrastructure_list)} critical infrastructure items")
            return infrastructure_list
            
        except Exception as e:
            self.logger.error(f"Error getting critical infrastructure at ({lat}, {lon}): {e}")
            return []
    
    def _calculate_distance(self, lat1, lon1, lat2, lon2):
        """
        Calculate distance between two points in meters
        
        Args:
            lat1, lon1: First point coordinates
            lat2, lon2: Second point coordinates
            
        Returns:
            float: Distance in meters
        """
        try:
            from math import radians, cos, sin, asin, sqrt
            
            # Convert to radians
            lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
            
            # Haversine formula
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
            c = 2 * asin(sqrt(a))
            
            # Earth's radius in meters
            r = 6371000
            
            return c * r
            
        except Exception as e:
            self.logger.error(f"Error calculating distance: {e}")
            return 0.0
    
    def _extract_coordinates(self, geometry, default_lat, default_lon):
        """
        Extract latitude and longitude from geometry object
        
        Args:
            geometry: Shapely geometry object (Point, Polygon, LineString, etc.)
            default_lat (float): Default latitude if extraction fails
            default_lon (float): Default longitude if extraction fails
            
        Returns:
            dict: Dictionary with 'latitude' and 'longitude' keys
        """
        try:
            if geometry is None:
                return {'latitude': default_lat, 'longitude': default_lon}
            
            # For Point geometry - use x, y attributes
            if hasattr(geometry, 'x') and hasattr(geometry, 'y'):
                return {'latitude': geometry.y, 'longitude': geometry.x}
            
            # For Polygon geometry - use centroid
            if hasattr(geometry, 'centroid'):
                centroid = geometry.centroid
                return {'latitude': centroid.y, 'longitude': centroid.x}
            
            # For LineString or other geometries - use first coordinate
            if hasattr(geometry, 'coords'):
                coords = list(geometry.coords)
                if coords:
                    # coords is list of (x, y) tuples, where x=longitude, y=latitude
                    lon, lat = coords[0]
                    return {'latitude': lat, 'longitude': lon}
            
            # For MultiPolygon - use centroid of first polygon
            if hasattr(geometry, 'geoms'):
                for geom in geometry.geoms:
                    if hasattr(geom, 'centroid'):
                        centroid = geom.centroid
                        return {'latitude': centroid.y, 'longitude': centroid.x}
            
            # Fallback to default coordinates
            self.logger.warning(f"Could not extract coordinates from geometry type: {type(geometry)}")
            return {'latitude': default_lat, 'longitude': default_lon}
            
        except Exception as e:
            self.logger.error(f"Error extracting coordinates from geometry: {e}")
            return {'latitude': default_lat, 'longitude': default_lon}
    

    
    def _determine_category(self, amenity_type):
        """
        Determine category based on amenity type
        
        Args:
            amenity_type (str): The amenity type from OSM
            
        Returns:
            str: Category name
        """
        category_mapping = {
            # Healthcare
            'hospital': 'hospital',
            'clinic': 'hospital',
            'emergency_ward': 'hospital',
            
            # Education
            'school': 'school',
            'university': 'school',
            'college': 'school',
            
            # Government & Emergency Services
            'police': 'government',
            'fire_station': 'government',
            'government': 'government',
            
            # Transport
            'airport': 'transport',
            'railway_station': 'transport',
            'bus_station': 'transport',
            
            # Utilities
            'power_station': 'utilities',
            'water_treatment': 'utilities',
            'gas_station': 'utilities',
            
            # Emergency
            'emergency_phone': 'emergency',
            'shelter': 'emergency',
            'refuge': 'emergency'
        }
        
        return category_mapping.get(amenity_type, 'other')
    
    def _extract_relevant_tags(self, row):
        """
        Extract relevant tags from OSM row
        
        Args:
            row: OSM row with tags
            
        Returns:
            dict: Relevant tags
        """
        relevant_tags = {}
        
        # Common relevant tags
        tag_keys = ['name', 'amenity', 'building', 'emergency', 'healthcare', 
                   'operator', 'phone', 'website', 'opening_hours']
        
        for key in tag_keys:
            if key in row and pd.notna(row[key]):
                relevant_tags[key] = str(row[key])
        
        return relevant_tags
    
    def get_infrastructure_summary(self, infrastructure_list):
        """
        Get summary of found infrastructure
        
        Args:
            infrastructure_list (list): List of infrastructure dictionaries
            
        Returns:
            dict: Summary statistics
        """
        if not infrastructure_list:
            return {
                'total_count': 0,
                'categories': {},
                'closest_distance': 0,
                'farthest_distance': 0
            }
        
        categories = {}
        distances = []
        
        for item in infrastructure_list:
            category = item['category']
            categories[category] = categories.get(category, 0) + 1
            distances.append(item['distance_meters'])
        
        return {
            'total_count': len(infrastructure_list),
            'categories': categories,
            'closest_distance': min(distances) if distances else 0,
            'farthest_distance': max(distances) if distances else 0,
            'average_distance': sum(distances) / len(distances) if distances else 0
        }

# Example usage function
def get_amenities_example(lat, lon, radius=2000):
    """
    Example function (from test.py) - kept for compatibility
    
    Args:
        lat (float): Latitude
        lon (float): Longitude
        radius (int): Search radius in meters
        
    Returns:
        pandas.DataFrame: GeoDataFrame with found amenities
    """
    finder = OSMInfrastructureFinder(radius)
    return finder.get_amenities(lat, lon, radius)

if __name__ == "__main__":
    # Example usage
    finder = OSMInfrastructureFinder()
    
    # Test with Delhi coordinates
    lat, lon = 28.6139, 77.2090
    
    print("Searching for critical infrastructure in Delhi...")
    infrastructure = finder.get_critical_infrastructure(lat, lon)
    
    print(f"\nFound {len(infrastructure)} critical infrastructure items:")
    for item in infrastructure[:5]:  # Show first 5
        print(f"- {item['name']} ({item['category']}) at {item['distance_meters']:.0f}m")
    
    summary = finder.get_infrastructure_summary(infrastructure)
    print(f"\nSummary: {summary}") 