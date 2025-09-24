"""Unit tests for weather service."""

import unittest
from unittest.mock import Mock, patch
from weather_cli.models.data_models import WeatherData, Location
from weather_cli.services.weather_service import WeatherService, WeatherDataNotFoundError
from weather_cli.services.api_client import APIClientError, InvalidResponseError, NetworkError


class TestWeatherService(unittest.TestCase):
    """Test cases for WeatherService."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_api_client = Mock()
        self.weather_service = WeatherService(api_client=self.mock_api_client)
        
        self.test_location = Location(
            zip_code="12345",
            latitude=40.7128,
            longitude=-74.0060,
            city="New York",
            state="NY"
        )
    
    def test_get_current_weather_success(self):
        """Test successful weather data retrieval."""
        # Mock Points API response
        points_response = {
            'properties': {
                'observationStations': 'https://api.weather.gov/gridpoints/OKX/32,34/stations'
            }
        }
        
        # Mock observation stations response
        stations_response = {
            'features': [
                {'id': 'KNYC'}
            ]
        }
        
        # Mock current observations response
        observations_response = {
            'properties': {
                'temperature': {'value': 22.2},
                'textDescription': 'Partly Cloudy',
                'precipitationLastHour': {'value': 0.0}
            }
        }
        
        # Configure mock API client
        self.mock_api_client.get.side_effect = [
            points_response,
            stations_response,
            observations_response
        ]
        
        # Call method
        result = self.weather_service.get_current_weather(self.test_location)
        
        # Verify result
        self.assertIsInstance(result, WeatherData)
        self.assertAlmostEqual(result.temperature_c, 22.2, places=1)
        self.assertAlmostEqual(result.temperature_f, 72.0, places=1)
        self.assertEqual(result.precipitation_probability, 0)
        self.assertEqual(result.conditions, "Partly Cloudy")
        self.assertEqual(result.location, "New York, NY")
        
        # Verify API calls
        self.assertEqual(self.mock_api_client.get.call_count, 3)
    
    def test_get_current_weather_with_precipitation(self):
        """Test weather data retrieval with precipitation."""
        # Mock responses with precipitation
        points_response = {
            'properties': {
                'observationStations': 'https://api.weather.gov/gridpoints/OKX/32,34/stations'
            }
        }
        
        stations_response = {
            'features': [{'id': 'KNYC'}]
        }
        
        observations_response = {
            'properties': {
                'temperature': {'value': 15.0},
                'textDescription': 'Light Rain',
                'precipitationLastHour': {'value': 2.5}  # 2.5mm of rain
            }
        }
        
        self.mock_api_client.get.side_effect = [
            points_response,
            stations_response,
            observations_response
        ]
        
        result = self.weather_service.get_current_weather(self.test_location)
        
        self.assertAlmostEqual(result.temperature_c, 15.0, places=1)
        self.assertAlmostEqual(result.temperature_f, 59.0, places=1)
        self.assertEqual(result.precipitation_probability, 25)  # 2.5mm * 10
        self.assertEqual(result.conditions, "Light Rain")
    
    def test_get_current_weather_missing_temperature(self):
        """Test handling of missing temperature data."""
        points_response = {
            'properties': {
                'observationStations': 'https://api.weather.gov/gridpoints/OKX/32,34/stations'
            }
        }
        
        stations_response = {
            'features': [{'id': 'KNYC'}]
        }
        
        observations_response = {
            'properties': {
                'textDescription': 'Clear'
                # Missing temperature data
            }
        }
        
        self.mock_api_client.get.side_effect = [
            points_response,
            stations_response,
            observations_response
        ]
        
        with self.assertRaises(InvalidResponseError) as context:
            self.weather_service.get_current_weather(self.test_location)
        
        self.assertIn("Temperature data not available", str(context.exception))
    
    def test_get_current_weather_null_temperature(self):
        """Test handling of null temperature value."""
        points_response = {
            'properties': {
                'observationStations': 'https://api.weather.gov/gridpoints/OKX/32,34/stations'
            }
        }
        
        stations_response = {
            'features': [{'id': 'KNYC'}]
        }
        
        observations_response = {
            'properties': {
                'temperature': {'value': None},  # Null temperature
                'textDescription': 'Clear'
            }
        }
        
        self.mock_api_client.get.side_effect = [
            points_response,
            stations_response,
            observations_response
        ]
        
        with self.assertRaises(InvalidResponseError) as context:
            self.weather_service.get_current_weather(self.test_location)
        
        self.assertIn("Temperature value not available", str(context.exception))
    
    def test_get_current_weather_no_observation_stations(self):
        """Test handling when no observation stations are available."""
        points_response = {
            'properties': {
                'observationStations': 'https://api.weather.gov/gridpoints/OKX/32,34/stations'
            }
        }
        
        stations_response = {
            'features': []  # No stations available
        }
        
        self.mock_api_client.get.side_effect = [
            points_response,
            stations_response
        ]
        
        with self.assertRaises(InvalidResponseError) as context:
            self.weather_service.get_current_weather(self.test_location)
        
        self.assertIn("No observation stations available", str(context.exception))
    
    def test_get_current_weather_invalid_points_response(self):
        """Test handling of invalid Points API response."""
        invalid_points_response = {
            # Missing 'properties' field
        }
        
        self.mock_api_client.get.return_value = invalid_points_response
        
        with self.assertRaises(InvalidResponseError) as context:
            self.weather_service.get_current_weather(self.test_location)
        
        self.assertIn("Invalid Points API response", str(context.exception))
    
    def test_get_current_weather_network_error(self):
        """Test handling of network errors."""
        self.mock_api_client.get.side_effect = NetworkError("Network connectivity error")
        
        with self.assertRaises(NetworkError):
            self.weather_service.get_current_weather(self.test_location)
    
    def test_get_current_weather_location_not_found(self):
        """Test handling when weather data is not found for location."""
        self.mock_api_client.get.side_effect = InvalidResponseError("Location not found")
        
        with self.assertRaises(WeatherDataNotFoundError) as context:
            self.weather_service.get_current_weather(self.test_location)
        
        self.assertIn("Weather data not available for New York, NY", str(context.exception))
    
    def test_extract_conditions_with_text_description(self):
        """Test condition extraction with text description."""
        observations = {
            'textDescription': 'Partly Cloudy',
            'icon': 'https://api.weather.gov/icons/land/day/sct?size=medium'
        }
        
        result = self.weather_service._extract_conditions(observations)
        self.assertEqual(result, 'Partly Cloudy')
    
    def test_extract_conditions_with_icon_fallback(self):
        """Test condition extraction falling back to icon."""
        observations = {
            'textDescription': None,
            'icon': 'https://api.weather.gov/icons/land/day/clear?size=medium'
        }
        
        result = self.weather_service._extract_conditions(observations)
        self.assertEqual(result, 'Clear')
    
    def test_extract_conditions_with_underscore_icon(self):
        """Test condition extraction with underscore in icon name."""
        observations = {
            'textDescription': None,
            'icon': 'https://api.weather.gov/icons/land/day/partly_cloudy?size=medium'
        }
        
        result = self.weather_service._extract_conditions(observations)
        self.assertEqual(result, 'Partly Cloudy')
    
    def test_extract_conditions_unknown_fallback(self):
        """Test condition extraction with no available data."""
        observations = {
            'textDescription': None,
            'icon': None
        }
        
        result = self.weather_service._extract_conditions(observations)
        self.assertEqual(result, 'Unknown')
    
    def test_celsius_to_fahrenheit_conversion(self):
        """Test temperature conversion from Celsius to Fahrenheit."""
        # Test common temperatures
        self.assertAlmostEqual(self.weather_service._celsius_to_fahrenheit(0), 32.0, places=1)
        self.assertAlmostEqual(self.weather_service._celsius_to_fahrenheit(100), 212.0, places=1)
        self.assertAlmostEqual(self.weather_service._celsius_to_fahrenheit(20), 68.0, places=1)
        self.assertAlmostEqual(self.weather_service._celsius_to_fahrenheit(-10), 14.0, places=1)
    
    def test_extract_precipitation_probability_with_recent_rain(self):
        """Test precipitation probability calculation with recent rain."""
        observations = {
            'precipitationLastHour': {'value': 5.0}  # 5mm of rain
        }
        
        result = self.weather_service._extract_precipitation_probability(observations)
        self.assertEqual(result, 50)  # 5.0 * 10 = 50%
    
    def test_extract_precipitation_probability_heavy_rain_cap(self):
        """Test precipitation probability caps at 100%."""
        observations = {
            'precipitationLastHour': {'value': 15.0}  # 15mm of rain
        }
        
        result = self.weather_service._extract_precipitation_probability(observations)
        self.assertEqual(result, 100)  # Capped at 100%
    
    def test_extract_precipitation_probability_no_data(self):
        """Test precipitation probability with no data."""
        observations = {}
        
        result = self.weather_service._extract_precipitation_probability(observations)
        self.assertEqual(result, 0)  # Default to 0%
    
    def test_extract_precipitation_probability_null_value(self):
        """Test precipitation probability with null value."""
        observations = {
            'precipitationLastHour': {'value': None}
        }
        
        result = self.weather_service._extract_precipitation_probability(observations)
        self.assertEqual(result, 0)  # Default to 0%


if __name__ == '__main__':
    unittest.main()