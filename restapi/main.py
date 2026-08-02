"""
FastAPI REST API for Seismic Events and System Logs

Provides endpoints for retrieving earthquake events with critical infrastructure
and system logs with pagination support.
"""

import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from database import DatabaseManager
from logger import request_id_var, setup_logger
from models import (
    AlertRequest,
    AlertResponse,
    EarthquakeEventsResponse,
    ErrorResponse,
    SystemLogsResponse,
)

# Set up structured logging
logger = setup_logger('seismo_api')

# Global database manager instance
db_manager = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - connect/disconnect database"""
    global db_manager
    
    logger.info("Starting API server", extra={'component': 'lifespan'})
    
    # Startup
    db_manager = DatabaseManager()
    if not await db_manager.connect():
        logger.error("Failed to connect to database", extra={'component': 'lifespan'})
        raise Exception("Failed to connect to database")
    
    logger.info("Database connected successfully", extra={'component': 'lifespan'})
    
    # Create tables if they don't exist
    await db_manager.create_table_if_not_exists()
    logger.info("Tables verified", extra={'component': 'lifespan'})
    
    yield
    
    # Shutdown
    if db_manager:
        await db_manager.disconnect()
        logger.info("Database disconnected", extra={'component': 'lifespan'})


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


# --- Middleware: Request ID & Logging ---
@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """Add request ID and log all requests"""
    # Generate request ID
    request_id = str(uuid.uuid4())[:8]
    request_id_var.set(request_id)
    
    # Log request
    logger.info(
        f"Incoming request: {request.method} {request.url.path}",
        extra={
            'request_id': request_id,
            'method': request.method,
            'path': request.url.path,
            'query_params': str(request.query_params),
            'component': 'middleware',
        }
    )
    
    start_time = time.time()
    
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        
        # Log response
        logger.info(
            f"Request completed: {request.method} {request.url.path} - {response.status_code}",
            extra={
                'request_id': request_id,
                'method': request.method,
                'path': request.url.path,
                'status_code': response.status_code,
                'duration_ms': round(process_time * 1000, 2),
                'component': 'middleware',
            }
        )
        
        # Add request ID to response headers
        response.headers['X-Request-ID'] = request_id
        return response
        
    except Exception as e:
        process_time = time.time() - start_time
        logger.error(
            f"Request failed: {request.method} {request.url.path} - {str(e)}",
            extra={
                'request_id': request_id,
                'method': request.method,
                'path': request.url.path,
                'duration_ms': round(process_time * 1000, 2),
                'component': 'middleware',
                'error': str(e),
            },
            exc_info=True
        )
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error", "request_id": request_id}
        )


# --- Exception Handler ---
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled exceptions"""
    logger.error(
        f"Unhandled exception: {str(exc)}",
        extra={
            'path': request.url.path,
            'method': request.method,
            'component': 'exception_handler',
        },
        exc_info=True
    )
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)}
    )


@app.get("/", response_model=dict)
async def root():
    """Root endpoint with API information"""
    logger.info("Root endpoint accessed", extra={'component': 'root'})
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
        logger.info(
            f"Retrieved {len(result.get('events', []))} earthquake events",
            extra={
                'component': 'api',
                'page': page,
                'page_size': page_size,
                'total_count': result.get('pagination', {}).get('total_count', 0),
            }
        )
        return EarthquakeEventsResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to retrieve earthquake events: {str(e)}",
            extra={'component': 'api', 'page': page, 'page_size': page_size},
            exc_info=True
        )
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
        logger.info(
            f"Retrieved {len(result.get('logs', []))} system logs",
            extra={
                'component': 'api',
                'page': page,
                'page_size': page_size,
                'total_count': result.get('pagination', {}).get('total_count', 0),
            }
        )
        return SystemLogsResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to retrieve system logs: {str(e)}",
            extra={'component': 'api', 'page': page, 'page_size': page_size},
            exc_info=True
        )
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

        logger.info(
            f"Dispatching CAP alert for event {payload.event_id}",
            extra={
                'component': 'api',
                'event_id': payload.event_id,
                'target_service': payload.target_services.value,
                'severity': payload.severity.value,
                'urgency': payload.urgency.value,
            }
        )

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
            logger.error(
                "Failed to log alert to system logs",
                extra={'component': 'api', 'event_id': payload.event_id}
            )
            raise HTTPException(status_code=500, detail="Failed to log alert to system logs")

        logger.info(
            f"CAP alert dispatched successfully for event {payload.event_id}",
            extra={'component': 'api', 'event_id': payload.event_id}
        )

        return AlertResponse(
            message="Alert dispatched and logged successfully",
            status="success"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to send alert: {str(e)}",
            extra={'component': 'api', 'event_id': payload.event_id},
            exc_info=True
        )
        raise HTTPException(status_code=500, detail=f"Failed to send alert: {str(e)}")


@app.get("/health", response_model=dict)
async def health_check():
    """Health check endpoint"""
    try:
        if not db_manager or not db_manager.connection:
            logger.warning("Health check: database disconnected", extra={'component': 'health'})
            return {"status": "unhealthy", "database": "disconnected"}
        
        # Test database connection
        await db_manager.connection.execute("SELECT 1")
        logger.info("Health check: healthy", extra={'component': 'health'})
        return {"status": "healthy", "database": "connected"}
        
    except Exception as e:
        logger.error(
            f"Health check failed: {str(e)}",
            extra={'component': 'health'},
            exc_info=True
        )
        return {"status": "unhealthy", "database": "error", "error": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9001)