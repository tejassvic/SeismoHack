"""
Database seed script - Populates earthquake_db with sample data for testing.

Run this after starting PostgreSQL to see data in the dashboard immediately.
The scraper bot will add real data later.

Usage:
    cd scripts && python seed_data.py
"""

import asyncio
import asyncpg
import json
import os
from datetime import datetime, timezone, timedelta

DB_CONFIG = {
    'database': os.getenv('DB_NAME', 'earthquake_db'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'mysecret'),
    'host': os.getenv('DB_HOST', '127.0.0.1'),
    'port': int(os.getenv('DB_PORT', '5432')),
}

SAMPLE_EVENTS = [
    {
        'event_id': 'EQ-SEED-2025-001',
        'event_name': 'EQ-SEED-Delhi-Region',
        'origin_time': datetime(2025, 3, 21, 12, 34, 56, tzinfo=timezone.utc),
        'latitude': 28.6139,
        'longitude': 77.2090,
        'event_type': 'Reviewed',
        'magnitude': 5.2,
        'depth_km': 10.0,
        'empirical_radius_adj': 45.67,
        'strong_radius_adj': 22.34,
        'max_radius_adj': 89.12,
        'empirical_area': 6550.0,
        'strong_area': 1567.0,
        'max_area': 24950.0,
        'critical_structures': [
            {'osm_id': 'node_1001', 'distance_meters': 3500.0, 'distance_km': 3.5, 'urgency': 'High'},
            {'osm_id': 'node_1002', 'distance_meters': 8200.0, 'distance_km': 8.2, 'urgency': 'Medium'},
            {'osm_id': 'node_1003', 'distance_meters': 15000.0, 'distance_km': 15.0, 'urgency': 'Low'},
        ],
    },
    {
        'event_id': 'EQ-SEED-2025-002',
        'event_name': 'EQ-SEED-Mumbai-Region',
        'origin_time': datetime(2025, 3, 20, 8, 15, 30, tzinfo=timezone.utc),
        'latitude': 19.0760,
        'longitude': 72.8777,
        'event_type': 'Reviewed',
        'magnitude': 4.1,
        'depth_km': 25.0,
        'empirical_radius_adj': 18.23,
        'strong_radius_adj': 5.67,
        'max_radius_adj': 35.45,
        'empirical_area': 1044.0,
        'strong_area': 101.0,
        'max_area': 3948.0,
        'critical_structures': [
            {'osm_id': 'node_2001', 'distance_meters': 1200.0, 'distance_km': 1.2, 'urgency': 'High'},
            {'osm_id': 'node_2002', 'distance_meters': 5000.0, 'distance_km': 5.0, 'urgency': 'Medium'},
        ],
    },
    {
        'event_id': 'EQ-SEED-2025-003',
        'event_name': 'EQ-SEED-Bangalore-Region',
        'origin_time': datetime(2025, 3, 19, 16, 45, 0, tzinfo=timezone.utc),
        'latitude': 12.9716,
        'longitude': 77.5946,
        'event_type': 'Reviewed',
        'magnitude': 3.8,
        'depth_km': 30.0,
        'empirical_radius_adj': 12.56,
        'strong_radius_adj': 3.21,
        'max_radius_adj': 25.89,
        'empirical_area': 495.0,
        'strong_area': 32.0,
        'max_area': 2105.0,
        'critical_structures': [
            {'osm_id': 'node_3001', 'distance_meters': 800.0, 'distance_km': 0.8, 'urgency': 'High'},
            {'osm_id': 'node_3002', 'distance_meters': 3000.0, 'distance_km': 3.0, 'urgency': 'Low'},
        ],
    },
    {
        'event_id': 'EQ-SEED-2025-004',
        'event_name': 'EQ-SEED-Kolkata-Region',
        'origin_time': datetime(2025, 3, 18, 22, 10, 15, tzinfo=timezone.utc),
        'latitude': 22.5726,
        'longitude': 88.3639,
        'event_type': 'Reviewed',
        'magnitude': 6.7,
        'depth_km': 8.0,
        'empirical_radius_adj': 120.34,
        'strong_radius_adj': 55.67,
        'max_radius_adj': 250.78,
        'empirical_area': 45490.0,
        'strong_area': 9734.0,
        'max_area': 197522.0,
        'critical_structures': [
            {'osm_id': 'node_4001', 'distance_meters': 500.0, 'distance_km': 0.5, 'urgency': 'High'},
            {'osm_id': 'node_4002', 'distance_meters': 2000.0, 'distance_km': 2.0, 'urgency': 'High'},
            {'osm_id': 'node_4003', 'distance_meters': 10000.0, 'distance_km': 10.0, 'urgency': 'Medium'},
            {'osm_id': 'node_4004', 'distance_meters': 50000.0, 'distance_km': 50.0, 'urgency': 'Low'},
        ],
    },
    {
        'event_id': 'EQ-SEED-2025-005',
        'event_name': 'EQ-SEED-Chennai-Region',
        'origin_time': datetime(2025, 3, 17, 14, 30, 0, tzinfo=timezone.utc),
        'latitude': 13.0827,
        'longitude': 80.2707,
        'event_type': 'Reviewed',
        'magnitude': 4.5,
        'depth_km': 18.0,
        'empirical_radius_adj': 25.67,
        'strong_radius_adj': 8.92,
        'max_radius_adj': 55.34,
        'empirical_area': 2069.0,
        'strong_area': 250.0,
        'max_area': 9620.0,
        'critical_structures': [
            {'osm_id': 'node_5001', 'distance_meters': 1500.0, 'distance_km': 1.5, 'urgency': 'High'},
        ],
    },
]

SAMPLE_INFRASTRUCTURE = [
    {'osm_id': 'node_1001', 'name': 'Delhi Central Hospital', 'category': 'hospital', 'amenity_type': 'hospital', 'latitude': 28.6200, 'longitude': 77.2150, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_1002', 'name': 'Delhi Public School', 'category': 'school', 'amenity_type': 'school', 'latitude': 28.6400, 'longitude': 77.1800, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_1003', 'name': 'Delhi Fire Station', 'category': 'government', 'amenity_type': 'fire_station', 'latitude': 28.6700, 'longitude': 77.2500, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_2001', 'name': 'Mumbai General Hospital', 'category': 'hospital', 'amenity_type': 'hospital', 'latitude': 19.0800, 'longitude': 72.8800, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_2002', 'name': 'Mumbai University', 'category': 'school', 'amenity_type': 'university', 'latitude': 19.0500, 'longitude': 72.8600, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_3001', 'name': 'Bangalore City Clinic', 'category': 'hospital', 'amenity_type': 'clinic', 'latitude': 12.9750, 'longitude': 77.6000, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_3002', 'name': 'Bangalore Bus Station', 'category': 'transport', 'amenity_type': 'bus_station', 'latitude': 12.9600, 'longitude': 77.5800, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_4001', 'name': 'Kolkata Medical College', 'category': 'hospital', 'amenity_type': 'hospital', 'latitude': 22.5750, 'longitude': 88.3700, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_4002', 'name': 'Kolkata Police HQ', 'category': 'government', 'amenity_type': 'police', 'latitude': 22.5800, 'longitude': 88.3500, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_4003', 'name': 'Kolkata Airport', 'category': 'transport', 'amenity_type': 'airport', 'latitude': 22.6500, 'longitude': 88.4400, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_4004', 'name': 'Kolkata Power Station', 'category': 'utilities', 'amenity_type': 'power_station', 'latitude': 22.5200, 'longitude': 88.3000, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
    {'osm_id': 'node_5001', 'name': 'Chennai Emergency Shelter', 'category': 'emergency', 'amenity_type': 'shelter', 'latitude': 13.0850, 'longitude': 80.2750, 'geometry_type': 'Point', 'geometry_data': '{}', 'tags': '{}'},
]

SAMPLE_LOGS = [
    {'event_type': 'Seismic Event', 'description': 'Magnitude 5.2 earthquake detected in Delhi region'},
    {'event_type': 'Map Update', 'description': 'Map updated with infrastructure data for Delhi region'},
    {'event_type': 'Seismic Event', 'description': 'Magnitude 4.1 earthquake detected in Mumbai region'},
    {'event_type': 'Map Update', 'description': 'Map updated with infrastructure data for Mumbai region'},
    {'event_type': 'Seismic Event', 'description': 'Magnitude 3.8 earthquake detected in Bangalore region'},
    {'event_type': 'Cap Alert', 'description': 'CAP Alert issued for event EQ-SEED-2025-001 | Affected Area: Delhi NCR | Target Services: Police | Severity: Severe | Urgency: Immediate'},
]


async def seed():
    """Seed the database with sample data"""
    conn = await asyncpg.connect(**DB_CONFIG)
    
    try:
        # Check if already seeded
        count = await conn.fetchval("SELECT COUNT(*) FROM earthquake_events")
        if count > 0:
            print(f"Database already has {count} events. Skipping seed.")
            return
        
        print("Seeding database with sample data...")
        
        # Insert infrastructure
        for infra in SAMPLE_INFRASTRUCTURE:
            await conn.execute("""
                INSERT INTO critical_infrastructures (osm_id, name, category, amenity_type, latitude, longitude, geometry_type, geometry_data, tags)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                ON CONFLICT (osm_id) DO NOTHING
            """, infra['osm_id'], infra['name'], infra['category'], infra['amenity_type'],
                infra['latitude'], infra['longitude'], infra['geometry_type'],
                infra['geometry_data'], infra['tags'])
        print(f"  ✓ Inserted {len(SAMPLE_INFRASTRUCTURE)} infrastructure items")
        
        # Insert events
        for event in SAMPLE_EVENTS:
            await conn.execute("""
                INSERT INTO earthquake_events (event_id, event_name, origin_time, latitude, longitude, event_type, magnitude, depth_km, empirical_radius_adj, strong_radius_adj, max_radius_adj, empirical_area, strong_area, max_area, critical_structures)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
                ON CONFLICT (event_id) DO NOTHING
            """, event['event_id'], event['event_name'], event['origin_time'],
                event['latitude'], event['longitude'], event['event_type'],
                event['magnitude'], event['depth_km'],
                event['empirical_radius_adj'], event['strong_radius_adj'], event['max_radius_adj'],
                event['empirical_area'], event['strong_area'], event['max_area'],
                [json.dumps(s) for s in event['critical_structures']])
        print(f"  ✓ Inserted {len(SAMPLE_EVENTS)} earthquake events")
        
        # Insert logs
        for log in SAMPLE_LOGS:
            await conn.execute("""
                INSERT INTO system_logs (event_type, description)
                VALUES ($1, $2)
            """, log['event_type'], log['description'])
        print(f"  ✓ Inserted {len(SAMPLE_LOGS)} system logs")
        
        print("\n✅ Database seeded successfully!")
        print(f"   Events: {len(SAMPLE_EVENTS)}")
        print(f"   Infrastructure: {len(SAMPLE_INFRASTRUCTURE)}")
        print(f"   Logs: {len(SAMPLE_LOGS)}")
        
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(seed())