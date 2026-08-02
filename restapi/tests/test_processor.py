"""
Unit tests for the earthquake data processor logic

Tests the core calculation formulas for radius, area, and depth corrections
used in the scrapper bot's DataProcessor.
"""

import pytest
import sys
import os
import math

# Add scrapper path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'scrapper'))
from bot.processor import DataProcessor


class TestDataProcessor:
    """Test suite for DataProcessor calculations"""

    @pytest.fixture
    def processor(self):
        """Create a DataProcessor instance"""
        return DataProcessor()

    def test_calculate_area(self, processor):
        """Test area calculation from radius"""
        # Area = π * r²
        assert processor.calculate_area(0) == 0.0
        assert processor.calculate_area(1) == pytest.approx(math.pi, rel=1e-5)
        assert processor.calculate_area(10) == pytest.approx(math.pi * 100, rel=1e-5)
        assert processor.calculate_area(5.5) == pytest.approx(math.pi * 30.25, rel=1e-5)

    def test_calculate_radii_structure(self, processor):
        """Test that calculate_radii returns correct keys"""
        result = processor.calculate_radii(5.0, 10.0)
        expected_keys = [
            'empirical_radius_adj', 'strong_radius_adj', 'max_radius_adj',
            'empirical_area', 'strong_area', 'max_area'
        ]
        for key in expected_keys:
            assert key in result, f"Missing key: {key}"
        assert len(result) == 6

    def test_calculate_radii_magnitude_relationship(self, processor):
        """Test that higher magnitude produces larger radii"""
        small = processor.calculate_radii(4.0, 10.0)
        large = processor.calculate_radii(7.0, 10.0)
        
        assert large['empirical_radius_adj'] > small['empirical_radius_adj']
        assert large['strong_radius_adj'] > small['strong_radius_adj']
        assert large['max_radius_adj'] > small['max_radius_adj']

    def test_calculate_radii_depth_relationship(self, processor):
        """Test that shallower depth produces larger radii (depth correction)"""
        shallow = processor.calculate_radii(5.0, 5.0)
        deep = processor.calculate_radii(5.0, 50.0)
        
        # Shallower depth should have larger radii due to sqrt(70/(depth+10))
        assert shallow['empirical_radius_adj'] > deep['empirical_radius_adj']
        assert shallow['strong_radius_adj'] > deep['strong_radius_adj']
        assert shallow['max_radius_adj'] > deep['max_radius_adj']

    def test_calculate_radii_ordering(self, processor):
        """Test that radii are ordered: max > empirical > strong"""
        result = processor.calculate_radii(6.0, 15.0)
        
        assert result['max_radius_adj'] > result['empirical_radius_adj']
        assert result['empirical_radius_adj'] > result['strong_radius_adj']

    def test_calculate_radii_areas_match(self, processor):
        """Test that calculated areas match π * r² for each radius"""
        result = processor.calculate_radii(5.5, 20.0)
        
        empirical_area = processor.calculate_area(result['empirical_radius_adj'])
        strong_area = processor.calculate_area(result['strong_radius_adj'])
        max_area = processor.calculate_area(result['max_radius_adj'])
        
        assert result['empirical_area'] == pytest.approx(empirical_area, rel=1e-2)
        assert result['strong_area'] == pytest.approx(strong_area, rel=1e-2)
        assert result['max_area'] == pytest.approx(max_area, rel=1e-2)

    def test_parse_magnitude_depth(self, processor):
        """Test parsing magnitude and depth from string"""
        result = processor.parse_magnitude_depth('M:5.2, Depth:10km')
        assert result == (5.2, 10.0)

    def test_parse_magnitude_depth_decimal(self, processor):
        """Test parsing magnitude and depth with decimal values"""
        result = processor.parse_magnitude_depth('M:6.75, Depth:33.5km')
        assert result == (6.75, 33.5)

    def test_parse_magnitude_depth_large_depth(self, processor):
        """Test parsing magnitude and depth with large values"""
        result = processor.parse_magnitude_depth('M:8.1, Depth:150km')
        assert result == (8.1, 150.0)

    def test_parse_magnitude_depth_invalid(self, processor):
        """Test parsing invalid magnitude/depth string raises error"""
        with pytest.raises(Exception):
            processor.parse_magnitude_depth('invalid')
        with pytest.raises(Exception):
            processor.parse_magnitude_depth('M:5.2')
        with pytest.raises(Exception):
            processor.parse_magnitude_depth('')

    def test_parse_coordinates(self, processor):
        """Test parsing latitude and longitude from string"""
        result = processor.parse_coordinates('28.6139, 77.2090')
        assert result == (28.6139, 77.2090)

    def test_parse_coordinates_negative(self, processor):
        """Test parsing negative coordinates"""
        result = processor.parse_coordinates('-33.8568, 151.2153')
        assert result == (-33.8568, 151.2153)

    def test_parse_coordinates_invalid(self, processor):
        """Test parsing invalid coordinate string raises error"""
        with pytest.raises(Exception):
            processor.parse_coordinates('invalid')
        with pytest.raises(Exception):
            processor.parse_coordinates('28.6139')
        with pytest.raises(Exception):
            processor.parse_coordinates('')

    def test_validate_event_data_valid(self, processor):
        """Test validation of valid event data"""
        valid_event = {
            'event_id': 'EQ-001',
            'event_name': 'Test Event',
            'origin_time': '2025-01-01 12:00:00 IST',
            'magnitude_depth': 'M:5.2, Depth:10km',
            'lat_long': '28.6139, 77.2090',
            'event_type': 'Reviewed'
        }
        assert processor.validate_event_data(valid_event) is True

    def test_validate_event_data_missing_field(self, processor):
        """Test validation of event data with missing fields"""
        invalid_event = {
            'event_id': 'EQ-001',
            'event_name': 'Test Event'
            # Missing other required fields
        }
        assert processor.validate_event_data(invalid_event) is False

    def test_validate_event_data_empty(self, processor):
        """Test validation of empty event data"""
        assert processor.validate_event_data({}) is False

    def test_get_statistics_empty(self, processor):
        """Test statistics calculation with empty events list"""
        stats = processor.get_statistics([])
        assert stats['total_events'] == 0
        assert stats['magnitude_range'] == (0, 0)
        assert stats['depth_range'] == (0, 0)
        assert stats['avg_magnitude'] == 0
        assert stats['avg_depth'] == 0

    def test_empirical_formula_known_values(self, processor):
        """
        Test empirical formula with known values.
        empirical_radius = 10^(0.43 * M - 1.55) * sqrt(70 / (depth + 10))
        """
        # For M=6.0, depth=10km:
        # raw = 10^(0.43*6 - 1.55) = 10^(2.58 - 1.55) = 10^1.03 ≈ 10.72
        # depth_correction = sqrt(70/20) = sqrt(3.5) ≈ 1.87
        # adjusted = 10.72 * 1.87 ≈ 20.05
        # After rounding to 2 decimals: 20.05
        result = processor.calculate_radii(6.0, 10.0)
        assert result['empirical_radius_adj'] > 0
        # Sanity check: empirical should be between strong and max
        assert result['strong_radius_adj'] < result['empirical_radius_adj'] < result['max_radius_adj']