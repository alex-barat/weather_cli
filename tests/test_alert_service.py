"""Unit tests for AlertService."""

import unittest
from unittest.mock import Mock, patch
from datetime import datetime
from weather_cli.services.alert_service import AlertService
from weather_cli.services.api_client import APIClientError, InvalidResponseError
from weather_cli.models.data_models import Location, Advisory


class TestAlertService(unittest.TestCase):
    """Test cases for AlertService."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_api_client = Mock()
        self.alert_service = AlertService(api_client=self.mock_api_client)
        
        # Sample location for testing
        self.test_location = Location(
            zip_code="12345",
            latitude=40.7128,
            longitude=-74.0060,
            city="New York",
            state="NY"
        )
    
    def test_init_with_api_client(self):
        """Test AlertService initialization with provided API client."""
        service = AlertService(api_client=self.mock_api_client)
        self.assertEqual(service.api_client, self.mock_api_client)
        self.assertEqual(service.alerts_base_url, "https://api.weather.gov/alerts/active")
    
    def test_init_without_api_client(self):
        """Test AlertService initialization without API client creates default."""
        service = AlertService()
        self.assertIsNotNone(service.api_client)
        self.assertEqual(service.alerts_base_url, "https://api.weather.gov/alerts/active")
    
    def test_get_active_advisories_success(self):
        """Test successful retrieval of active advisories."""
        # Mock API response
        mock_response = {
            "features": [
                {
                    "properties": {
                        "event": "Heat Advisory",
                        "severity": "Moderate",
                        "description": "Dangerous heat conditions expected",
                        "onset": "2024-07-15T12:00:00Z",
                        "ends": "2024-07-15T20:00:00Z",
                        "@id": "https://api.weather.gov/alerts/urn:oid:2.49.0.1.840.0.123"
                    }
                },
                {
                    "properties": {
                        "event": "Thunderstorm Warning",
                        "severity": "Severe",
                        "description": "Severe thunderstorms approaching",
                        "onset": "2024-07-15T14:00:00Z",
                        "ends": "2024-07-15T18:00:00Z",
                        "@id": "https://api.weather.gov/alerts/urn:oid:2.49.0.1.840.0.124"
                    }
                }
            ]
        }
        
        self.mock_api_client.get.return_value = mock_response
        
        # Call method
        advisories = self.alert_service.get_active_advisories(self.test_location)
        
        # Verify API call
        self.mock_api_client.get.assert_called_once()
        call_args = self.mock_api_client.get.call_args
        self.assertEqual(call_args[0][0], "https://api.weather.gov/alerts/active")
        
        # Check params separately to handle floating point precision
        params = call_args[1]['params']
        self.assertEqual(params['status'], 'actual')
        self.assertEqual(params['message_type'], 'alert')
        self.assertIn('point', params)
        # Verify the point format contains the correct lat,lon
        point_parts = params['point'].split(',')
        self.assertEqual(len(point_parts), 2)
        self.assertAlmostEqual(float(point_parts[0]), 40.7128, places=4)
        self.assertAlmostEqual(float(point_parts[1]), -74.0060, places=4)
        
        # Verify results
        self.assertEqual(len(advisories), 2)
        
        # Check first advisory
        self.assertEqual(advisories[0].type, "Heat Advisory")
        self.assertEqual(advisories[0].severity, "Moderate")
        self.assertEqual(advisories[0].description, "Dangerous heat conditions expected")
        self.assertEqual(advisories[0].url, "https://api.weather.gov/alerts/urn:oid:2.49.0.1.840.0.123")
        
        # Check second advisory
        self.assertEqual(advisories[1].type, "Thunderstorm Warning")
        self.assertEqual(advisories[1].severity, "Severe")
        self.assertEqual(advisories[1].description, "Severe thunderstorms approaching")
    
    def test_get_active_advisories_empty_response(self):
        """Test handling of empty advisories response."""
        mock_response = {"features": []}
        self.mock_api_client.get.return_value = mock_response
        
        advisories = self.alert_service.get_active_advisories(self.test_location)
        
        self.assertEqual(len(advisories), 0)
    
    def test_get_active_advisories_api_error(self):
        """Test handling of API client errors."""
        self.mock_api_client.get.side_effect = APIClientError("Network error")
        
        with self.assertRaises(APIClientError):
            self.alert_service.get_active_advisories(self.test_location)
    
    def test_parse_alerts_response_missing_features(self):
        """Test parsing response with missing features field."""
        invalid_response = {"invalid": "response"}
        
        with self.assertRaises(InvalidResponseError) as context:
            self.alert_service._parse_alerts_response(invalid_response)
        
        self.assertIn("missing 'features' field", str(context.exception))
    
    def test_parse_alerts_response_malformed_feature(self):
        """Test parsing response with malformed features."""
        response_with_malformed = {
            "features": [
                {"invalid": "feature"},  # Missing properties
                {
                    "properties": {
                        "event": "Valid Advisory",
                        "severity": "Minor",
                        "description": "Valid description",
                        "onset": "2024-07-15T12:00:00Z",
                        "ends": "2024-07-15T20:00:00Z",
                        "@id": "https://api.weather.gov/alerts/valid"
                    }
                }
            ]
        }
        
        advisories = self.alert_service._parse_alerts_response(response_with_malformed)
        
        # Should skip malformed feature and return only valid one
        self.assertEqual(len(advisories), 1)
        self.assertEqual(advisories[0].type, "Valid Advisory")
    
    def test_parse_alerts_response_missing_fields(self):
        """Test parsing response with missing optional fields."""
        response_minimal = {
            "features": [
                {
                    "properties": {
                        # Missing most fields, should use defaults
                    }
                }
            ]
        }
        
        advisories = self.alert_service._parse_alerts_response(response_minimal)
        
        self.assertEqual(len(advisories), 1)
        self.assertEqual(advisories[0].type, "Unknown Advisory")
        self.assertEqual(advisories[0].severity, "Unknown")
        self.assertEqual(advisories[0].description, "")
        self.assertIsNone(advisories[0].start_time)
        self.assertIsNone(advisories[0].end_time)
        self.assertEqual(advisories[0].url, "")
    
    def test_parse_datetime_valid_formats(self):
        """Test parsing various valid datetime formats."""
        test_cases = [
            ("2024-07-15T12:00:00Z", datetime(2024, 7, 15, 12, 0, 0)),
            ("2024-07-15T12:00:00", datetime(2024, 7, 15, 12, 0, 0)),
            ("2024-07-15T12:00:00.123Z", datetime(2024, 7, 15, 12, 0, 0, 123000)),
            ("2024-07-15T12:00:00+05:00", datetime(2024, 7, 15, 12, 0, 0)),
            ("2024-07-15T12:00:00-05:00", datetime(2024, 7, 15, 12, 0, 0)),
            ("2024-07-15 12:00:00", datetime(2024, 7, 15, 12, 0, 0)),
            ("2024-07-15", datetime(2024, 7, 15, 0, 0, 0)),
        ]
        
        for datetime_str, expected in test_cases:
            with self.subTest(datetime_str=datetime_str):
                result = self.alert_service._parse_datetime(datetime_str)
                self.assertEqual(result, expected)
    
    def test_parse_datetime_invalid_formats(self):
        """Test parsing invalid datetime formats."""
        invalid_cases = [
            None,
            "",
            "invalid-date",
            "2024-13-45T25:70:80",
            "not-a-date-at-all"
        ]
        
        for datetime_str in invalid_cases:
            with self.subTest(datetime_str=datetime_str):
                result = self.alert_service._parse_datetime(datetime_str)
                self.assertIsNone(result)
    
    def test_group_advisories_by_severity(self):
        """Test grouping advisories by severity level."""
        advisories = [
            Advisory("Heat Advisory", "Extreme", "Extreme heat", None, None, ""),
            Advisory("Wind Advisory", "Moderate", "Strong winds", None, None, ""),
            Advisory("Flood Warning", "Severe", "Flash flooding", None, None, ""),
            Advisory("Frost Advisory", "Minor", "Light frost", None, None, ""),
            Advisory("Unknown Alert", "Custom", "Custom severity", None, None, "")
        ]
        
        grouped = self.alert_service.group_advisories_by_severity(advisories)
        
        # Check that advisories are grouped correctly
        self.assertEqual(len(grouped["Extreme"]), 1)
        self.assertEqual(len(grouped["Severe"]), 1)
        self.assertEqual(len(grouped["Moderate"]), 1)
        self.assertEqual(len(grouped["Minor"]), 1)
        self.assertEqual(len(grouped["Unknown"]), 1)  # Custom severity goes to Unknown
        
        # Verify specific advisories
        self.assertEqual(grouped["Extreme"][0].type, "Heat Advisory")
        self.assertEqual(grouped["Severe"][0].type, "Flood Warning")
        self.assertEqual(grouped["Moderate"][0].type, "Wind Advisory")
        self.assertEqual(grouped["Minor"][0].type, "Frost Advisory")
        self.assertEqual(grouped["Unknown"][0].type, "Unknown Alert")
    
    def test_group_advisories_by_severity_empty_list(self):
        """Test grouping empty list of advisories by severity."""
        grouped = self.alert_service.group_advisories_by_severity([])
        self.assertEqual(len(grouped), 0)
    
    def test_group_advisories_by_type(self):
        """Test grouping advisories by type."""
        advisories = [
            Advisory("Heat Advisory", "Moderate", "Heat warning 1", None, None, ""),
            Advisory("Heat Advisory", "Severe", "Heat warning 2", None, None, ""),
            Advisory("Flood Warning", "Severe", "Flood warning", None, None, ""),
            Advisory("Wind Advisory", "Minor", "Wind warning", None, None, "")
        ]
        
        grouped = self.alert_service.group_advisories_by_type(advisories)
        
        # Check grouping
        self.assertEqual(len(grouped), 3)
        self.assertEqual(len(grouped["Heat Advisory"]), 2)
        self.assertEqual(len(grouped["Flood Warning"]), 1)
        self.assertEqual(len(grouped["Wind Advisory"]), 1)
        
        # Verify specific advisories
        self.assertEqual(grouped["Heat Advisory"][0].description, "Heat warning 1")
        self.assertEqual(grouped["Heat Advisory"][1].description, "Heat warning 2")
        self.assertEqual(grouped["Flood Warning"][0].description, "Flood warning")
        self.assertEqual(grouped["Wind Advisory"][0].description, "Wind warning")
    
    def test_group_advisories_by_type_empty_list(self):
        """Test grouping empty list of advisories by type."""
        grouped = self.alert_service.group_advisories_by_type([])
        self.assertEqual(len(grouped), 0)


if __name__ == '__main__':
    unittest.main()