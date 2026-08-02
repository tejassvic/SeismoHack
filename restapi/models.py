"""
Pydantic models for request/response validation
"""

import json
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, validator

class PaginationParams(BaseModel):
    """Pagination parameters for API requests"""
    page: int = Field(default=1, ge=1, description="Page number (1-based)")
    page_size: int = Field(default=10, ge=1, le=100, description="Number of items per page")

class PaginationInfo(BaseModel):
    """Pagination information in API responses"""
    page: int
    page_size: int
    total_count: int
    total_pages: int

class CriticalInfrastructure(BaseModel):
    """Critical infrastructure model"""
    id: int
    osm_id: str
    name: Optional[str]
    category: Optional[str]
    amenity_type: Optional[str]
    latitude: float
    longitude: float
    geometry_type: Optional[str]
    tags: Optional[Dict[str, Any]] = Field(default_factory=dict)

class EarthquakeEvent(BaseModel):
    """Earthquake event model"""
    event_id: str
    event_name: Optional[str]
    origin_time: datetime
    latitude: float
    longitude: float
    event_type: Optional[str]
    magnitude: Optional[float]
    depth_km: Optional[float]

    empirical_radius_adj: Optional[float]
    empirical_area: Optional[float]

    strong_radius_adj: Optional[float]
    strong_area: Optional[float]

    max_radius_adj: Optional[float]
    max_area: Optional[float]

    critical_infrastructure: Optional[List[Dict[str, Any]]] = []
    created_at: datetime

    @validator("critical_infrastructure", pre=True)
    def parse_critical_structures(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                raise ValueError("Invalid JSON string for critical_infrastructure")
        return v

class CriticalInfrastructures(BaseModel):
    infrastructure: str
    distance_meters: float
    distance_km: float
    urgency: str

class SystemLog(BaseModel):
    """System log model"""
    id: int
    date: datetime
    event_type: str
    description: str

class TargetServicesEnum(str, Enum):
    """Enum for target services"""
    police = "Police"
    fire_department = "Fire Department"
    hospitals = "Hospitals"
    emergency_medical_services = "Emergency Medical Services"
    public_broadcast = "Public Broadcast"

class SeverityEnum(str, Enum):
    """Enum for severity levels"""
    extreme = "Extreme"
    severe = "Severe"
    moderate = "Moderate"
    minor = "Minor"
    unknown = "Unknown"

class UrgencyEnum(str, Enum):
    """Enum for urgency levels"""
    immediate = "Immediate"
    expected = "Expected"
    future = "Future"
    past = "Past"
    unknown = "Unknown"

class AlertRequest(BaseModel):
    """Request model for sending an alert"""
    event_id: str = Field(..., description="Unique identifier of the seismic event")
    area_description: str = Field(..., description="Description of the affected area")
    target_services: TargetServicesEnum = Field(..., description="Service(s) to notify")
    severity: SeverityEnum = Field(..., description="Severity of the alert")
    urgency: UrgencyEnum = Field(..., description="Urgency of the alert")

class AlertResponse(BaseModel):
    """Response model for sent alert"""
    message: str
    status: str

class EarthquakeEventsResponse(BaseModel):
    """Response model for earthquake events endpoint"""
    events: List[EarthquakeEvent]
    pagination: PaginationInfo

class SystemLogsResponse(BaseModel):
    """Response model for system logs endpoint"""
    logs: List[SystemLog]
    pagination: PaginationInfo
    stats: Dict[str, Any] = Field(default_factory=dict, description="Statistics about the logs")

class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: Optional[str] = None 