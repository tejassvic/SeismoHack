"""
FastAPI REST API for Seismic Events and System Logs

Provides endpoints for retrieving earthquake events with critical infrastructure
and system logs with pagination support.
"""

from fastapi import FastAPI, HTTPException, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import Optional

from database import DatabaseManager
from models import (
    PaginationParams,
    EarthquakeEventsResponse,
    SystemLogsResponse,
    ErrorResponse,
    AlertRequest, 
    AlertResponse
)

# Global database manager instance
db_manager = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - connect/disconnect database"""
    global db_manager
    
    # Startup
    db_manager = DatabaseManager()
    if not await db_manager.connect():
        raise Exception("Failed to connect to database")
    
    # Create tables if they don't exist
    # await db_manager.create_table_if_not_exists()
    
    yield
    
    # Shutdown
    if db_manager:
        await db_manager.disconnect()

# Create FastAPI app
app = FastAPI(
    title="Seismic Events API",
    description="REST API for retrieving earthquake events and system logs",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # React frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", response_model=dict)
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Seismic Events API",
        "version": "1.0.0",
        "endpoints": {
            "earthquake_events": "/api/v1/earthquake-events",
            "system_logs": "/api/v1/system-logs"
        }
    }

@app.get(
    "/api/v1/earthquake-events",
    response_model=EarthquakeEventsResponse,
    responses={
        200: {"description": "Successfully retrieved earthquake events"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    },
    summary="Get earthquake events with pagination",
    description="Retrieve earthquake events with their linked critical infrastructure. Results are paginated and ordered by origin time (newest first)."
)
async def get_earthquake_events(
    page: int = Query(default=1, ge=1, description="Page number (1-based)"),
    page_size: int = Query(default=10, ge=1, le=100, description="Number of items per page")
):
    """
    Get earthquake events with pagination and critical infrastructure
    
    - **page**: Page number (1-based)
    - **page_size**: Number of items per page (max 100)
    
    Returns earthquake events with their linked critical infrastructure.
    """
    try:
        if not db_manager:
            raise HTTPException(status_code=500, detail="Database not connected")
        
        result = await db_manager.get_earthquake_events(page=page, page_size=page_size)
        return EarthquakeEventsResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve earthquake events: {str(e)}")

@app.get(
    "/api/v1/system-logs",
    response_model=SystemLogsResponse,
    responses={
        200: {"description": "Successfully retrieved system logs"},
        500: {"model": ErrorResponse, "description": "Internal server error"}
    },
    summary="Get system logs with pagination",
    description="Retrieve system logs with pagination. Results are ordered by date (newest first)."
)
async def get_system_logs(
    page: int = Query(default=1, ge=1, description="Page number (1-based)"),
    page_size: int = Query(default=10, ge=1, le=100, description="Number of items per page")
):
    """
    Get system logs with pagination
    
    - **page**: Page number (1-based)
    - **page_size**: Number of items per page (max 100)
    
    Returns system logs including seismic events and map updates.
    """
    try:
        if not db_manager:
            raise HTTPException(status_code=500, detail="Database not connected")
        
        result = await db_manager.get_system_logs(page=page, page_size=page_size)
        return SystemLogsResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve system logs: {str(e)}")

@app.post(
    "/api/v1/send-alert",
    response_model=AlertResponse,
    responses={
        200: {"description": "Alert successfully sent"},
        400: {"model": ErrorResponse, "description": "Invalid input"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    summary="Send a disaster alert",
    description="Submit a simulated alert with event ID, affected area description, severity, urgency, and target service."
)
async def send_alert(payload: AlertRequest):
    """
    Simulate a CAP alert dispatch and store it in system logs
    
    - **event_id**: ID of the seismic event
    - **area_description**: Description of affected area
    - **target_services**: Intended recipients (e.g., Police, EMS)
    - **severity**: Level of severity
    - **urgency**: Urgency level
    """
    try:
        if not db_manager:
            raise HTTPException(status_code=500, detail="Database not connected")

        # Format the description for system_logs
        log_description = (
            f"CAP Alert issued for event_id '{payload.event_id}' | "
            f"Affected Area: {payload.area_description} | "
            f"Target Services: {payload.target_services.value} | "
            f"Severity: {payload.severity.value} | Urgency: {payload.urgency.value}"
        )

        success = await db_manager.add_system_log(
            event_type="Cap Alert",
            description=log_description
        )

        if not success:
            raise HTTPException(status_code=500, detail="Failed to log alert to system logs")

        return AlertResponse(
            message="Alert dispatched and logged successfully",
            status="success"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send alert: {str(e)}")



@app.get("/health", response_model=dict)
async def health_check():
    """Health check endpoint"""
    try:
        if not db_manager or not db_manager.connection:
            return {"status": "unhealthy", "database": "disconnected"}
        
        # Test database connection
        await db_manager.connection.execute("SELECT 1")
        return {"status": "healthy", "database": "connected"}
        
    except Exception as e:
        return {"status": "unhealthy", "database": "error", "error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9001) 