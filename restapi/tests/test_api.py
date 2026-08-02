"""
Unit tests for the REST API endpoints

Tests the FastAPI application endpoints using TestClient.
These tests mock the database layer to avoid requiring a real database.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

from fastapi.testclient import TestClient
from database import DatabaseManager


def create_mock_db_manager():
    """Create a mock database manager instance with all methods mocked"""
    mock = MagicMock(spec=DatabaseManager)
    mock.connect = AsyncMock(return_value=True)
    mock.disconnect = AsyncMock()
    mock.create_table_if_not_exists = AsyncMock(return_value=True)
    mock.get_earthquake_events = AsyncMock(return_value={
        'events': [{
            'event_id': 'EQ-2025-01',
            'event_name': 'EQ-Test-Event',
            'origin_time': datetime(2025, 1, 1, 12, 0, 0),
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
            'critical_infrastructure': [{'osm_id': 'node_12345', 'name': 'City Hospital', 'category': 'hospital', 'urgency': 'High', 'distance_km': 3.5}],
            'created_at': datetime(2025, 1, 1, 12, 0, 0)
        }],
        'pagination': {'page': 1, 'page_size': 10, 'total_count': 1, 'total_pages': 1}
    })
    mock.get_system_logs = AsyncMock(return_value={
        'logs': [{'id': 1, 'date': datetime(2025, 1, 1, 12, 0, 0), 'event_type': 'Seismic Event', 'description': 'Test log entry'}],
        'stats': {'total_logs': 1, 'seismic_event_count': 1, 'map_update_count': 0, 'cap_alert_count': 0},
        'pagination': {'page': 1, 'page_size': 10, 'total_count': 1, 'total_pages': 1}
    })
    mock.add_system_log = AsyncMock(return_value=True)
    mock.connection = MagicMock()
    mock.connection.execute = AsyncMock()
    return mock


@pytest.fixture
def mock_db():
    """Create a mock database manager and patch it in main before testing.

    main.py binds DatabaseManager via ``from database import DatabaseManager``,
    so we must patch ``main.DatabaseManager`` (the reference actually used).
    Because ``main`` is cached after the first import, patching
    ``database.DatabaseManager`` alone does NOT update ``main.DatabaseManager``,
    which caused later tests to keep using a stale mock from the first test.
    """
    mock_instance = create_mock_db_manager()
    with patch('main.DatabaseManager', return_value=mock_instance):
        import main as main_module
        main_module.db_manager = mock_instance
        yield mock_instance, main_module.app


class TestAPI:
    """Test suite for the REST API"""

    def test_root_endpoint(self, mock_db):
        mock_db_instance, app = mock_db
        with TestClient(app) as client:
            response = client.get("/")
            assert response.status_code == 200
            data = response.json()
            assert data["message"] == "Seismic Events API"
            assert "earthquake_events" in data["endpoints"]

    def test_health_check(self, mock_db):
        _, app = mock_db
        with TestClient(app) as client:
            response = client.get("/health")
            assert response.status_code == 200
            assert "status" in response.json()

    def test_get_earthquake_events_default_params(self, mock_db):
        _, app = mock_db
        with TestClient(app) as client:
            response = client.get("/api/v1/earthquake-events")
            assert response.status_code == 200
            data = response.json()
            assert "events" in data
            assert "pagination" in data

    def test_get_earthquake_events_custom_params(self, mock_db):
        mock_db_instance, app = mock_db
        with TestClient(app) as client:
            response = client.get("/api/v1/earthquake-events?page=2&page_size=5")
            assert response.status_code == 200
            mock_db_instance.get_earthquake_events.assert_called_with(page=2, page_size=5)

    def test_get_earthquake_events_invalid_page(self, mock_db):
        _, app = mock_db
        with TestClient(app) as client:
            response = client.get("/api/v1/earthquake-events?page=0")
            assert response.status_code == 422

    def test_get_earthquake_events_invalid_page_size(self, mock_db):
        _, app = mock_db
        with TestClient(app) as client:
            response = client.get("/api/v1/earthquake-events?page_size=200")
            assert response.status_code == 422

    def test_get_system_logs_default_params(self, mock_db):
        _, app = mock_db
        with TestClient(app) as client:
            response = client.get("/api/v1/system-logs")
            assert response.status_code == 200
            data = response.json()
            assert "logs" in data
            assert "pagination" in data
            assert "stats" in data

    def test_get_system_logs_custom_params(self, mock_db):
        mock_db_instance, app = mock_db
        with TestClient(app) as client:
            response = client.get("/api/v1/system-logs?page=3&page_size=20")
            assert response.status_code == 200
            mock_db_instance.get_system_logs.assert_called_with(page=3, page_size=20)

    def test_send_alert_success(self, mock_db):
        _, app = mock_db
        with TestClient(app) as client:
            response = client.post("/api/v1/send-alert", json={
                "event_id": "EQ-2025-01", "area_description": "Test area",
                "target_services": "Police", "severity": "Severe", "urgency": "Immediate"
            })
            assert response.status_code == 200
            assert response.json()["status"] == "success"

    def test_send_alert_missing_fields(self, mock_db):
        _, app = mock_db
        with TestClient(app) as client:
            response = client.post("/api/v1/send-alert", json={"event_id": "EQ-2025-01"})
            assert response.status_code == 422

    def test_send_alert_invalid_enum(self, mock_db):
        _, app = mock_db
        with TestClient(app) as client:
            response = client.post("/api/v1/send-alert", json={
                "event_id": "EQ-2025-01", "area_description": "Test",
                "target_services": "Invalid", "severity": "Invalid", "urgency": "Invalid"
            })
            assert response.status_code == 422

    def test_request_id_header(self, mock_db):
        _, app = mock_db
        with TestClient(app) as client:
            response = client.get("/")
            assert "X-Request-ID" in response.headers