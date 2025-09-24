"""Unit tests for LocationService."""

import unittest
from unittest.mock import Mock, patch
from weather_cli.services.location_service import LocationService, LocationNotFoundError
from weather_cli.services.api_client import APIClient, NetworkError, ServiceUnavailableError, InvalidResponseError
from weather_cli.models.data_models import Location


class TestLocationService(unittest.TestCase):
    """Test cases for LocationService."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_api_client = Mock(spec=APIClient)
        self.location_service = LocationService(api_client=self.mock_api_client)
    
    def test_resolve_zip_code_success(self):
        """Test successful zip code resolution."""
        # Mock successful API response
        mock_response = {
            "result": {
                "addressMatches": [
                    {
                        "coordinates": {
                            "x": -122.4194,
                            "y": 37.7749
                        },
                        "addressComponents": {
                            "city": "San Francisco",
                            "state": "CA"
                        }
                    }
                ]
            }
        }
        
        self.mock_api_client.get.return_value = mock_response
        
        # Test the service
        result = self.location_service.resolve_zip_code("94102")
        
        # Verify the result
        expected_location = Location(
            zip_code="94102",
            latitude=37.7749,
            longitude=-122.4194,
            city="San Francisco",
            state="CA"
        )
        
        self.assertEqual(result, expected_location)
        
        # Verify API was called correctly
        self.mock_api_client.get.assert_called_once_with(
            "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress",
            params={
                'address': '94102',
                'benchmark': 'Public_AR_Current',
                'format': 'json'
            }
        )
    
    def test_resolve_zip_code_with_plus_four(self):
        """Test zip code resolution with 5+4 format."""
        mock_response = {
            "result": {
                "addressMatches": [
                    {
                        "coordinates": {
                            "x": -74.0060,
                            "y": 40.7128
                        },
                        "addressComponents": {
                            "city": "New York",
                            "state": "NY"
                        }
                    }
                ]
            }
        }
        
        self.mock_api_client.get.return_value = mock_response
        
        result = self.location_service.resolve_zip_code("10001-1234")
        
        expected_location = Location(
            zip_code="10001-1234",
            latitude=40.7128,
            longitude=-74.0060,
            city="New York",
            state="NY"
        )
        
        self.assertEqual(result, expected_location)
    
    def test_resolve_zip_code_not_found_empty_matches(self):
        """Test handling of zip code not found (empty address matches)."""
        mock_response = {
            "result": {
                "addressMatches": []
            }
        }
        
        self.mock_api_client.get.return_value = mock_response
        
        with self.assertRaises(LocationNotFoundError) as context:
            self.location_service.resolve_zip_code("00000")
        
        self.assertIn("No location found for zip code 00000", str(context.exception))
    
    def test_resolve_zip_code_not_found_missing_matches(self):
        """Test handling of zip code not found (missing addressMatches field)."""
        mock_response = {
            "result": {}
        }
        
        self.mock_api_client.get.return_value = mock_response
        
        with self.assertRaises(LocationNotFoundError) as context:
            self.location_service.resolve_zip_code("00000")
        
        self.assertIn("No location found for zip code 00000", str(context.exception))
    
    def test_resolve_zip_code_invalid_response_missing_result(self):
        """Test handling of invalid API response (missing result field)."""
        mock_response = {}
        
        self.mock_api_client.get.return_value = mock_response
        
        with self.assertRaises(InvalidResponseError) as context:
            self.location_service.resolve_zip_code("12345")
        
        self.assertIn("missing 'result' field", str(context.exception))
    
    def test_resolve_zip_code_invalid_response_missing_coordinates(self):
        """Test handling of invalid API response (missing coordinates)."""
        mock_response = {
            "result": {
                "addressMatches": [
                    {
                        "addressComponents": {
                            "city": "Test City",
                            "state": "TS"
                        }
                    }
                ]
            }
        }
        
        self.mock_api_client.get.return_value = mock_response
        
        with self.assertRaises(InvalidResponseError) as context:
            self.location_service.resolve_zip_code("12345")
        
        self.assertIn("missing coordinates", str(context.exception))
    
    def test_resolve_zip_code_invalid_response_missing_address_components(self):
        """Test handling of invalid API response (missing address components)."""
        mock_response = {
            "result": {
                "addressMatches": [
                    {
                        "coordinates": {
                            "x": -122.4194,
                            "y": 37.7749
                        }
                    }
                ]
            }
        }
        
        self.mock_api_client.get.return_value = mock_response
        
        with self.assertRaises(InvalidResponseError) as context:
            self.location_service.resolve_zip_code("12345")
        
        self.assertIn("missing address components", str(context.exception))
    
    def test_resolve_zip_code_invalid_coordinates(self):
        """Test handling of invalid coordinate values."""
        mock_response = {
            "result": {
                "addressMatches": [
                    {
                        "coordinates": {
                            "x": "invalid",
                            "y": "invalid"
                        },
                        "addressComponents": {
                            "city": "Test City",
                            "state": "TS"
                        }
                    }
                ]
            }
        }
        
        self.mock_api_client.get.return_value = mock_response
        
        with self.assertRaises(InvalidResponseError) as context:
            self.location_service.resolve_zip_code("12345")
        
        self.assertIn("Failed to parse geocoding response", str(context.exception))
    
    def test_resolve_zip_code_missing_city_state_defaults(self):
        """Test handling of missing city/state with default values."""
        mock_response = {
            "result": {
                "addressMatches": [
                    {
                        "coordinates": {
                            "x": -122.4194,
                            "y": 37.7749
                        },
                        "addressComponents": {}
                    }
                ]
            }
        }
        
        self.mock_api_client.get.return_value = mock_response
        
        result = self.location_service.resolve_zip_code("12345")
        
        expected_location = Location(
            zip_code="12345",
            latitude=37.7749,
            longitude=-122.4194,
            city="Unknown",
            state="Unknown"
        )
        
        self.assertEqual(result, expected_location)
    
    def test_resolve_zip_code_network_error(self):
        """Test handling of network errors."""
        self.mock_api_client.get.side_effect = NetworkError("Network connectivity error")
        
        with self.assertRaises(NetworkError):
            self.location_service.resolve_zip_code("12345")
    
    def test_resolve_zip_code_service_unavailable(self):
        """Test handling of service unavailable errors."""
        self.mock_api_client.get.side_effect = ServiceUnavailableError("Service unavailable")
        
        with self.assertRaises(ServiceUnavailableError):
            self.location_service.resolve_zip_code("12345")
    
    def test_resolve_zip_code_invalid_response_error_not_found(self):
        """Test handling of InvalidResponseError that indicates location not found."""
        self.mock_api_client.get.side_effect = InvalidResponseError("Location not found")
        
        with self.assertRaises(LocationNotFoundError) as context:
            self.location_service.resolve_zip_code("12345")
        
        self.assertIn("Zip code 12345 not found", str(context.exception))
    
    def test_resolve_zip_code_invalid_response_error_other(self):
        """Test handling of InvalidResponseError for other reasons."""
        self.mock_api_client.get.side_effect = InvalidResponseError("Invalid request format")
        
        with self.assertRaises(InvalidResponseError) as context:
            self.location_service.resolve_zip_code("12345")
        
        self.assertIn("Invalid request format", str(context.exception))
    
    def test_default_api_client_creation(self):
        """Test that LocationService creates a default API client when none provided."""
        service = LocationService()
        self.assertIsInstance(service.api_client, APIClient)
    
    def test_geocoding_url_configuration(self):
        """Test that the geocoding URL is correctly configured."""
        service = LocationService()
        expected_url = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
        self.assertEqual(service.geocoding_base_url, expected_url)


if __name__ == '__main__':
    unittest.main()