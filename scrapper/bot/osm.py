"""
OpenStreetMap (OSM) integration module for the Scraper Bot.

Handles finding nearby critical infrastructure (hospitals, schools, police,
fire stations, etc.) using OSMnx and OpenStreetMap data.

The default OSMnx Overpass endpoint (overpass-api.de) is frequently slow or
unreachable. This module pre-configures OSMnx with a request timeout and
tries a list of Overpass mirrors in order, falling back to the next if one
fails or times out.
"""

import os

import osmnx as ox
import pandas as pd

from .logger import setup_logger

# --- OSMnx 2.x global settings ---
# Overpass API now rejects requests (HTTP 406) that lack a proper browser-like
# User-Agent / Referer. Set these on all requests regardless of endpoint.
ox.settings.http_user_agent = os.getenv(
    'OVERPASS_USER_AGENT',
    'SeismoHack/1.0 (educational seismic monitoring; github.com/tejassvic/SeismoHack)',
)
ox.settings.http_referer = os.getenv(
    'OVERPASS_REFERER', 'https://github.com/tejassvic/SeismoHack'
)
ox.settings.http_accept_language = 'en-US,en;q=0.9'

# Keep the request timeout short so a dead endpoint doesn't block the loop.
ox.settings.requests_timeout = int(os.getenv('OVERPASS_TIMEOUT', '45'))

# Overpass mirrors to try in order. The default OSMnx endpoint (overpass-api.de)
# is often unreachable or times out from many networks, so we put the most
# reliable mirror first and fall back through the rest. An explicit override
# via OVERPASS_URL takes first priority.
# NOTE: OSMnx appends "/interpreter" to settings.overpass_url itself, so these
# must be BASE URLs (no /interpreter suffix).
_OVERPASS_MIRRORS = [
    'https://maps.mail.ru/osm/tools/overpass/api',
    'https://overpass-api.de/api',
    'https://overpass.kumi.systems/api',
    'https://overpass.osm.jp/api',
]
override = os.getenv('OVERPASS_URL')
if override:
    _OVERPASS_MIRRORS.insert(0, override.rstrip('/'))


class OSMInfrastructureFinder:
    """
    Finds critical infrastructure near earthquake locations using
    OpenStreetMap data, with automatic Overpass mirror fallback.
    """

    def __init__(self, default_radius=2000):
        """
        Initialize the OSM infrastructure finder.

        Args:
            default_radius (int): Default search radius in meters
        """
        self.logger = setup_logger('osm_finder')
        self.default_radius = default_radius

        # Amenity tags that map to critical infrastructure categories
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
                "refuge",
            ]
        }

    def _query_amenities(self, lat, lon, radius, tags):
        """
        Query OSMnx for amenities, trying each Overpass mirror in turn.

        Returns:
            pandas.DataFrame: GeoDataFrame with found amenities (empty if none)
        """
        last_error = None

        for endpoint in _OVERPASS_MIRRORS:
            try:
                # Point OSMnx 2.x at this mirror
                ox.settings.overpass_url = endpoint
                self.logger.info(f"Querying OSM using endpoint: {endpoint}")

                gdf = ox.features_from_point(
                    (lat, lon),
                    tags=tags,
                    dist=radius,
                )

                if not gdf.empty:
                    return gdf
                self.logger.warning(
                    f"No amenities found at ({lat}, {lon}) within {radius}m via {endpoint}"
                )
                return gdf

            except Exception as e:
                last_error = e
                self.logger.warning(
                    f"Overpass endpoint {endpoint} failed for ({lat}, {lon}): "
                    f"{type(e).__name__}: {e}"
                )
                continue

        self.logger.error(
            f"All Overpass endpoints failed for ({lat}, {lon}) within {radius}m. "
            f"Last error: {last_error}"
        )
        return pd.DataFrame()

    def get_amenities(self, lat, lon, radius=None, tags=None):
        """
        Get amenities near a specific location, with mirror fallback.

        Args:
            lat (float): Latitude
            lon (float): Longitude
            radius (int): Search radius in meters (default: self.default_radius)
            tags (dict): Tags dictionary for OSM search (default: self.tags)

        Returns:
            pandas.DataFrame: GeoDataFrame with found amenities
        """
        radius = radius or self.default_radius

        # Limit radius to prevent very large queries
        max_radius = 50000  # 50km max
        if radius > max_radius:
            self.logger.warning(
                f"Radius {radius}m exceeds maximum {max_radius}m, limiting to {max_radius}m"
            )
            radius = max_radius

        if tags is None:
            tags = self.tags

        self.logger.info(
            f"Searching for amenities at ({lat}, {lon}) within {radius}m radius"
        )

        return self._query_amenities(lat, lon, radius, tags)

    def get_critical_infrastructure(self, lat, lon, radius=None):
        """
        Get critical infrastructure near an earthquake location.

        Args:
            lat (float): Latitude of earthquake
            lon (float): Longitude of earthquake
            radius (int): Search radius in meters

        Returns:
            list: List of critical infrastructure dictionaries
        """
        try:
            radius = radius or self.default_radius
            self.logger.info(
                f"Searching for critical infrastructure at ({lat}, {lon}) within {radius}m..."
            )

            gdf = self.get_amenities(lat, lon, radius)

            if gdf.empty:
                return []

            infrastructure_list = []
            for idx, row in gdf.iterrows():
                amenity_type = row.get('amenity', 'unknown')
                category = self._determine_category(amenity_type)

                # Extract OSM ID properly (tuples for some geometries)
                osmid = row.get('osmid', idx)
                if isinstance(osmid, tuple):
                    osm_id_str = f"{osmid[0]}_{osmid[1]}"
                else:
                    osm_id_str = str(osmid)

                # Handle name field properly (convert nan to placeholder)
                name = row.get('name')
                if pd.isna(name):
                    name = f'Unknown {category}'

                coords = self._extract_coordinates(row.geometry, lat, lon)
                distance_meters = self._calculate_distance(
                    lat, lon, coords['latitude'], coords['longitude']
                )

                infrastructure_list.append({
                    'osm_id': osm_id_str,
                    'name': name,
                    'category': category,
                    'amenity_type': amenity_type,
                    'latitude': coords['latitude'],
                    'longitude': coords['longitude'],
                    'geometry': row.geometry,
                    'distance_meters': distance_meters,
                    'distance_km': distance_meters / 1000,
                    'tags': self._extract_relevant_tags(row),
                })

            self.logger.info(f"Found {len(infrastructure_list)} critical infrastructure items")
            return infrastructure_list

        except Exception as e:
            self.logger.error(
                f"Error getting critical infrastructure at ({lat}, {lon}): "
                f"{type(e).__name__}: {e}"
            )
            return []

    def _calculate_distance(self, lat1, lon1, lat2, lon2):
        """
        Calculate the haversine distance between two points in meters.

        Returns:
            float: Distance in meters
        """
        try:
            from math import asin, cos, radians, sin, sqrt

            lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
            c = 2 * asin(sqrt(a))

            return c * 6371000  # Earth's radius in meters

        except Exception as e:
            self.logger.error(f"Error calculating distance: {e}")
            return 0.0

    def _extract_coordinates(self, geometry, default_lat, default_lon):
        """
        Extract latitude and longitude from a Shapely geometry.

        Returns:
            dict: Dictionary with 'latitude' and 'longitude' keys
        """
        try:
            if geometry is None:
                return {'latitude': default_lat, 'longitude': default_lon}

            # Point geometry
            if hasattr(geometry, 'x') and hasattr(geometry, 'y'):
                return {'latitude': geometry.y, 'longitude': geometry.x}

            # Polygon / MultiPolygon / LineString — use centroid
            if hasattr(geometry, 'centroid'):
                centroid = geometry.centroid
                return {'latitude': centroid.y, 'longitude': centroid.x}

            # LineString / other geometries — first coordinate
            if hasattr(geometry, 'coords'):
                coords = list(geometry.coords)
                if coords:
                    lon, lat = coords[0]  # coords are (longitude, latitude)
                    return {'latitude': lat, 'longitude': lon}

            self.logger.warning(
                f"Could not extract coordinates from geometry type: {type(geometry)}"
            )
            return {'latitude': default_lat, 'longitude': default_lon}

        except Exception as e:
            self.logger.error(f"Error extracting coordinates from geometry: {e}")
            return {'latitude': default_lat, 'longitude': default_lon}

    def _determine_category(self, amenity_type):
        """
        Map an OSM amenity type to a critical infrastructure category.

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
            'refuge': 'emergency',
        }
        return category_mapping.get(amenity_type, 'other')

    def _extract_relevant_tags(self, row):
        """
        Extract relevant tags from an OSM row.

        Returns:
            dict: Relevant tags
        """
        relevant_tags = {}
        tag_keys = [
            'name', 'amenity', 'building', 'emergency', 'healthcare',
            'operator', 'phone', 'website', 'opening_hours',
        ]
        for key in tag_keys:
            if key in row and pd.notna(row[key]):
                relevant_tags[key] = str(row[key])
        return relevant_tags

    def get_infrastructure_summary(self, infrastructure_list):
        """
        Build summary statistics for a list of infrastructure items.

        Returns:
            dict: Summary statistics
        """
        if not infrastructure_list:
            return {
                'total_count': 0,
                'categories': {},
                'closest_distance': 0,
                'farthest_distance': 0,
            }

        categories = {}
        distances = []
        for item in infrastructure_list:
            categories[item['category']] = categories.get(item['category'], 0) + 1
            distances.append(item['distance_meters'])

        return {
            'total_count': len(infrastructure_list),
            'categories': categories,
            'closest_distance': min(distances) if distances else 0,
            'farthest_distance': max(distances) if distances else 0,
            'average_distance': sum(distances) / len(distances) if distances else 0,
        }