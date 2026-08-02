# database.py - Async SQLAlchemy ORM implementation
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from sqlalchemy import ARRAY, Float, Integer, String, TIMESTAMP, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .logger import setup_logger

load_dotenv()

# Base model class
class Base(DeclarativeBase):
    pass

# Database Models
class EarthquakeEvent(Base):
    __tablename__ = 'earthquake_events'

    event_id: Mapped[str] = mapped_column(String, primary_key=True)
    event_name: Mapped[Optional[str]] = mapped_column(String)
    origin_time: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    event_type: Mapped[str] = mapped_column(String)
    magnitude: Mapped[float] = mapped_column(Float)
    depth_km: Mapped[float] = mapped_column(Float)
    empirical_radius_adj: Mapped[float] = mapped_column(Float)
    strong_radius_adj: Mapped[float] = mapped_column(Float)
    max_radius_adj: Mapped[float] = mapped_column(Float)
    empirical_area: Mapped[float] = mapped_column(Float)
    strong_area: Mapped[float] = mapped_column(Float)
    max_area: Mapped[float] = mapped_column(Float)
    critical_structures: Mapped[Optional[List[str]]] = mapped_column(ARRAY(String))
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=text('CURRENT_TIMESTAMP'))

class CriticalInfrastructure(Base):
    __tablename__ = 'critical_infrastructures'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    osm_id: Mapped[str] = mapped_column(String, unique=True)
    name: Mapped[Optional[str]] = mapped_column(String)
    category: Mapped[str] = mapped_column(String)
    amenity_type: Mapped[str] = mapped_column(String)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    geometry_type: Mapped[str] = mapped_column(String)
    geometry_data: Mapped[str] = mapped_column(String)
    tags: Mapped[Dict[str, Any]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=text('CURRENT_TIMESTAMP'))

class SystemLog(Base):
    __tablename__ = 'system_logs'

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    date: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), server_default=text('CURRENT_TIMESTAMP'))
    event_type: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(String)

# Database Manager
class DatabaseManager:
    def __init__(self):
        self.engine = create_async_engine(
            f"postgresql+asyncpg://{os.getenv('DB_USER', 'postgres')}:{os.getenv('DB_PASSWORD', 'mysecret')}@{os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_NAME', 'earthquake_db')}",
            echo=True
        )
        self.async_session = async_sessionmaker(self.engine, expire_on_commit=False)
        self.logger = setup_logger('database_manager')

    @asynccontextmanager
    async def get_session(self):
        async with self.async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception as e:
                await session.rollback()
                raise e

    async def create_tables(self):
        """Create all tables defined in models"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def drop_tables(self):
        """Drop all tables"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)

    async def get_existing_event_ids(self) -> set:
        """Return set of existing event IDs"""
        async with self.get_session() as session:
            result = await session.execute(text("SELECT event_id FROM earthquake_events"))
            return {row[0] for row in result}

    async def insert_earthquake_data(self, rows: List[tuple]) -> int:
        """Insert batch earthquake data"""
        existing_ids = await self.get_existing_event_ids()
        new_rows = [row for row in rows if row[0] not in existing_ids]

        if not new_rows:
            return 0

        async with self.get_session() as session:
            for row in new_rows:
                event = EarthquakeEvent(
                    event_id=row[0],
                    event_name=row[1],
                    origin_time=row[2],
                    latitude=row[3],
                    longitude=row[4],
                    event_type=row[5],
                    magnitude=row[6],
                    depth_km=row[7],
                    empirical_radius_adj=row[8],
                    strong_radius_adj=row[9],
                    max_radius_adj=row[10],
                    empirical_area=row[11],
                    strong_area=row[12],
                    max_area=row[13],
                    critical_structures=row[14] if len(row) > 14 else []
                )
                session.add(event)
            return len(new_rows)


    async def filter_new_events(self, rows: List[tuple]) -> List[tuple]:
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

    async def insert_critical_infrastructure(self, infrastructure_list: List[Dict]) -> List[str]:
        """Insert or update critical infrastructure"""
        inserted_ids = []
        async with self.get_session() as session:
            for infra in infrastructure_list:
                stmt = """
                    INSERT INTO critical_infrastructures (
                        osm_id, name, category, amenity_type, latitude, longitude,
                        geometry_type, geometry_data, tags
                    ) VALUES (:osm_id, :name, :category, :amenity_type, :latitude, :longitude,
                              :geometry_type, :geometry_data, :tags)
                    ON CONFLICT (osm_id) DO UPDATE SET
                        name = EXCLUDED.name,
                        category = EXCLUDED.category,
                        amenity_type = EXCLUDED.amenity_type,
                        latitude = EXCLUDED.latitude,
                        longitude = EXCLUDED.longitude,
                        geometry_type = EXCLUDED.geometry_type,
                        geometry_data = EXCLUDED.geometry_data,
                        tags = EXCLUDED.tags
                    RETURNING id
                """
                result = await session.execute(
                    text(stmt),
                    {
                        "osm_id": infra['osm_id'],
                        "name": infra.get('name'),
                        "category": infra['category'],
                        "amenity_type": infra['amenity_type'],
                        "latitude": infra['latitude'],
                        "longitude": infra['longitude'],
                        "geometry_type": infra.get('geometry_type', 'Point'),
                        "geometry_data": str(infra.get('geometry', {})),
                        "tags": json.dumps(infra.get('tags', {}))
                    }
                )
                inserted_ids.append(infra['osm_id'])
        return inserted_ids

    async def add_system_log(self, event_type: str, description: str):
        """Add a system log entry"""
        async with self.get_session() as session:
            session.add(SystemLog(event_type=event_type, description=description))
            await session.commit()
    
    async def link_infrastructure_to_earthquake(self, event_id: str, infrastructure_data) -> bool:
        """
        Link critical infrastructure to an earthquake event

        Args:
            event_id (str): Earthquake event ID
            infrastructure_data (list): List of infrastructure dicts with osm_id, distance, urgency

        Returns:
            bool: True if linking successful
        """
        try:
            async with self.get_session() as session:
                stmt = """
                    UPDATE earthquake_events
                    SET critical_structures = :critical_structures
                    WHERE event_id = :event_id
                """
                # critical_structures is text[], so store as array of JSON strings
                critical_structures = [json.dumps(item) for item in infrastructure_data]
                await session.execute(
                    text(stmt),
                    {
                        "critical_structures": critical_structures,
                        "event_id": event_id
                    }
                )
                await session.commit()

                self.logger.info(f"Linked {len(infrastructure_data)} infrastructure items to earthquake {event_id}")
                return True

        except Exception as e:
            self.logger.error(f"Error linking infrastructure to earthquake {event_id}: {e}")
            return False


    async def test_connection(self) -> bool:
        """Test database connection"""
        try:
            async with self.get_session() as session:
                result = await session.execute(text("SELECT 1"))
                return bool(result.scalar())
        except Exception as e:
            self.logger.error(f"Connection test failed: {e}")
            return False

    async def close(self):
        """Close the database engine"""
        await self.engine.dispose()
