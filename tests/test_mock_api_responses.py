"""Mock API response tests for various weather conditions and scenarios."""

import unittest
from unittest.mock import Mock, patch
import json
from datetime import datetime, timezone

from weather_cli.models.data_models import Location, WeatherData, Advisory
from weather_cli.services.location_service import LocationService, LocationNotFoundError
from weather_cli.services.weather_service import WeatherService, WeatherDataNotFoundError
from weather_cli.services.alert_service import AlertService
from weather_cli.services.api_client import APIClient, NetworkError, ServiceUnavailableError, InvalidResponseError


class TestMockAPIResponsesWeatherConditions(unittest.TestCase):
    """Test various weather conditions with mock API responses."""
    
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
    
    def test_clear_sunny_weather_response(self):
        """Test clear, sunny weather conditions."""
        # Mock API responses for clear weather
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
                'temperature': {'value': 25.0},  # 25°C = 77°F
                'textDescription': 'Sunny',
                'precipitationLastHour': {'value': 0.0}
            }
        }
        
        self.mock_api_client.get.side_effect = [
            points_response,
            stations_response,
            observations_response
        ]
        
        result = self.weather_service.get_current_weather(self.test_location)
        
        self.assertAlmostEqual(result.temperature_c, 25.0, places=1)
        self.assertAlmostEqual(result.temperature_f, 77.0, places=1)
        self.assertEqual(result.precipitation_probability, 0)
        self.assertEqual(result.conditions, "Sunny")
    
    def test_rainy_weather_response(self):
        """Test rainy weather conditions."""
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
                'temperature': {'value': 18.0},  # 18°C = 64.4°F
                'textDescription': 'Light Rain',
                'precipitationLastHour': {'value': 3.5}  # 3.5mm = 35% chance
            }
        }
        
        self.mock_api_client.get.side_effect = [
            points_response,
            stations_response,
            observations_response
        ]
        
        result = self.weather_service.get_current_weather(self.test_location)
        
        self.assertAlmostEqual(result.temperature_c, 18.0, places=1)
        self.assertAlmostEqual(result.temperature_f, 64.4, places=1)
        self.assertEqual(result.precipitation_probability, 35)
        self.assertEqual(result.conditions, "Light Rain")
    
    def test_heavy_rain_weather_response(self):
        """Test heavy rain weather conditions."""
        observations_response = {
            'properties': {
                'temperature': {'value': 15.0},
                'textDescription': 'Heavy Rain',
                'precipitationLastHour': {'value': 12.0}  # 12mm = 100% (capped)
            }
        }
        
        self.mock_api_client.get.side_effect = [
            {'properties': {'observationStations': 'test'}},
            {'features': [{'id': 'KNYC'}]},
            observations_response
        ]
        
        result = self.weather_service.get_current_weather(self.test_location)
        
        self.assertEqual(result.precipitation_probability, 100)  # Capped at 100%
        self.assertEqual(result.conditions, "Heavy Rain")
    
    def test_snowy_weather_response(self):
        """Test snowy weather conditions."""
        observations_response = {
            'properties': {
                'temperature': {'value': -5.0},  # -5°C = 23°F
                'textDescription': 'Snow',
                'precipitationLastHour': {'value': 2.0}
            }
        }
        
        self.mock_api_client.get.side_effect = [
            {'properties': {'observationStations': 'test'}},
            {'features': [{'id': 'KNYC'}]},
            observations_response
        ]
        
        result = self.weather_service.get_current_weather(self.test_location)
        
        self.assertAlmostEqual(result.temperature_c, -5.0, places=1)
        self.assertAlmostEqual(result.temperature_f, 23.0, places=1)
        self.assertEqual(result.precipitation_probability, 20)
        self.assertEqual(result.conditions, "Snow")
    
    def test_cloudy_weather_response(self):
        """Test cloudy weather conditions."""
        observations_response = {
            'properties': {
                'temperature': {'value': 20.0},
                'textDescription': 'Mostly Cloudy',
                'precipitationLastHour': {'value': None}  # No precipitation data
            }
        }
        
        self.mock_api_client.get.side_effect = [
            {'properties': {'observationStations': 'test'}},
            {'features': [{'id': 'KNYC'}]},
            observations_response
        ]
        
        result = self.weather_service.get_current_weather(self.test_location)
        
        self.assertEqual(result.precipitation_probability, 0)  # Default when no data
        self.assertEqual(result.conditions, "Mostly Cloudy")
    
    def test_extreme_hot_weather_response(self):
        """Test extreme hot weather conditions."""
        observations_response = {
            'properties': {
                'temperature': {'value': 45.0},  # 45°C = 113°F
                'textDescription': 'Hot',
                'precipitationLastHour': {'value': 0.0}
            }
        }
        
        self.mock_api_client.get.side_effect = [
            {'properties': {'observationStations': 'test'}},
            {'features': [{'id': 'KNYC'}]},
            observations_response
        ]
        
        result = self.weather_service.get_current_weather(self.test_location)
        
        self.assertAlmostEqual(result.temperature_c, 45.0, places=1)
        self.assertAlmostEqual(result.temperature_f, 113.0, places=1)
        self.assertEqual(result.conditions, "Hot")
    
    def test_extreme_cold_weather_response(self):
        """Test extreme cold weather conditions."""
        observations_response = {
            'properties': {
                'temperature': {'value': -25.0},  # -25°C = -13°F
                'textDescription': 'Very Cold',
                'precipitationLastHour': {'value': 0.0}
            }
        }
        
        self.mock_api_client.get.side_effect = [
            {'properties': {'observationStations': 'test'}},
            {'features': [{'id': 'KNYC'}]},
            observations_response
        ]
        
        result = self.weather_service.get_current_weather(self.test_location)
        
        self.assertAlmostEqual(result.temperature_c, -25.0, places=1)
        self.assertAlmostEqual(result.temperature_f, -13.0, places=1)
        self.assertEqual(result.conditions, "Very Cold")
    
    def test_weather_with_icon_fallback(self):
        """Test weather condition extraction from icon when text description is missing."""
        observations_response = {
            'properties': {
                'temperature': {'value': 22.0},
                'textDescription': None,  # Missing text description
                'icon': 'https://api.weather.gov/icons/land/day/partly_cloudy?size=medium',
                'precipitationLastHour': {'value': 0.0}
            }
        }
        
        self.mock_api_client.get.side_effect = [
            {'properties': {'observationStations': 'test'}},
            {'features': [{'id': 'KNYC'}]},
            observations_response
        ]
        
        result = self.weather_service.get_current_weather(self.test_location)
        
        self.assertEqual(result.conditions, "Partly Cloudy")  # Extracted from icon


class TestMockAPIResponsesAdvisories(unittest.TestCase):
    """Test various weather advisory scenarios with mock API responses."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_api_client = Mock()
        self.alert_service = AlertService(api_client=self.mock_api_client)
        self.test_location = Location(
            zip_code="12345",
            latitude=40.7128,
            longitude=-74.0060,
            city="New York",
            state="NY"
        )
    
    def test_heat_advisory_response(self):
        """Test heat advisory response."""
        alerts_response = {
            'features': [
                {
                    'properties': {
                        'event': 'Heat Advisory',
                        'severity': 'Moderate',
                        'description': 'Hot temperatures and high humidity will combine to create a dangerous situation.',
                        'onset': '2024-07-15T12:00:00-04:00',
                        'ends': '2024-07-15T20:00:00-04:00',
                        '@id': 'https://forecast.weather.gov/showsigwx.php?warnzone=NYZ072'
                    }
                }
            ]
        }
        
        self.mock_api_client.get.return_value = alerts_response
        
        result = self.alert_service.get_active_advisories(self.test_location)
        
        self.assertEqual(len(result), 1)
        advisory = result[0]
        self.assertEqual(advisory.type, "Heat Advisory")
        self.assertEqual(advisory.severity, "Moderate")
        self.assertIn("Hot temperatures", advisory.description)
        self.assertIsNotNone(advisory.start_time)
        self.assertIsNotNone(advisory.end_time)
        self.assertIn("forecast.weather.gov", advisory.url)
    
    def test_winter_storm_warning_response(self):
        """Test winter storm warning response."""
        alerts_response = {
            'features': [
                {
                    'properties': {
                        'event': 'Winter Storm Warning',
                        'severity': 'Severe',
                        'description': 'Heavy snow expected. Total snow accumulations of 8 to 12 inches.',
                        'onset': '2024-01-15T18:00:00-05:00',
                        'ends': '2024-01-16T12:00:00-05:00',
                        '@id': 'https://forecast.weather.gov/showsigwx.php?warnzone=NYZ072'
                    }
                }
            ]
        }
        
        self.mock_api_client.get.return_value = alerts_response
        
        result = self.alert_service.get_active_advisories(self.test_location)
        
        self.assertEqual(len(result), 1)
        advisory = result[0]
        self.assertEqual(advisory.type, "Winter Storm Warning")
        self.assertEqual(advisory.severity, "Severe")
        self.assertIn("Heavy snow", advisory.description)
    
    def test_tornado_watch_response(self):
        """Test tornado watch response."""
        alerts_response = {
            'features': [
                {
                    'properties': {
                        'event': 'Tornado Watch',
                        'severity': 'Extreme',
                        'description': 'Conditions are favorable for the development of severe thunderstorms and tornadoes.',
                        'onset': '2024-05-15T14:00:00-05:00',
                        'ends': '2024-05-15T22:00:00-05:00',
                        '@id': 'https://forecast.weather.gov/showsigwx.php?warnzone=NYZ072'
                    }
                }
            ]
        }
        
        self.mock_api_client.get.return_value = alerts_response
        
        result = self.alert_service.get_active_advisories(self.test_location)
        
        self.assertEqual(len(result), 1)
        advisory = result[0]
        self.assertEqual(advisory.type, "Tornado Watch")
        self.assertEqual(advisory.severity, "Extreme")
        self.assertIn("tornadoes", advisory.description)
    
    def test_multiple_advisories_response(self):
        """Test multiple active advisories response."""
        alerts_response = {
            'features': [
                {
                    'properties': {
                        'event': 'Heat Advisory',
                        'severity': 'Moderate',
                        'description': 'Hot temperatures expected.',
                        'onset': '2024-07-15T12:00:00-04:00',
                        'ends': '2024-07-15T20:00:00-04:00',
                        '@id': 'https://forecast.weather.gov/showsigwx.php?warnzone=NYZ072'
                    }
                },
                {
                    'properties': {
                        'event': 'Air Quality Alert',
                        'severity': 'Minor',
                        'description': 'Air quality may be unhealthy for sensitive groups.',
                        'onset': '2024-07-15T06:00:00-04:00',
                        'ends': '2024-07-16T06:00:00-04:00',
                        '@id': 'https://forecast.weather.gov/showsigwx.php?warnzone=NYZ072'
                    }
                }
            ]
        }
        
        self.mock_api_client.get.return_value = alerts_response
        
        result = self.alert_service.get_active_advisories(self.test_location)
        
        self.assertEqual(len(result), 2)
        
        # Verify first advisory
        heat_advisory = result[0]
        self.assertEqual(heat_advisory.type, "Heat Advisory")
        self.assertEqual(heat_advisory.severity, "Moderate")
        
        # Verify second advisory
        air_quality_alert = result[1]
        self.assertEqual(air_quality_alert.type, "Air Quality Alert")
        self.assertEqual(air_quality_alert.severity, "Minor")
    
    def test_no_active_advisories_response(self):
        """Test response when no active advisories."""
        alerts_response = {
            'features': []  # No active alerts
        }
        
        self.mock_api_client.get.return_value = alerts_response
        
        result = self.alert_service.get_active_advisories(self.test_location)
        
        self.assertEqual(len(result), 0)
    
    def test_flood_warning_response(self):
        """Test flood warning response."""
        alerts_response = {
            'features': [
                {
                    'properties': {
                        'event': 'Flood Warning',
                        'severity': 'Severe',
                        'description': 'Flooding caused by excessive rainfall continues.',
                        'onset': '2024-06-15T08:00:00-04:00',
                        'ends': '2024-06-16T08:00:00-04:00',
                        '@id': 'https://forecast.weather.gov/showsigwx.php?warnzone=NYZ072'
                    }
                }
            ]
        }
        
        self.mock_api_client.get.return_value = alerts_response
        
        result = self.alert_service.get_active_advisories(self.test_location)
        
        self.assertEqual(len(result), 1)
        advisory = result[0]
        self.assertEqual(advisory.type, "Flood Warning")
        self.assertEqual(advisory.severity, "Severe")
        self.assertIn("Flooding", advisory.description)


class TestMockAPIResponsesLocationService(unittest.TestCase):
    """Test location service with various mock API responses."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_api_client = Mock()
        self.location_service = LocationService(api_client=self.mock_api_client)
    
    def test_successful_location_resolution(self):
        """Test successful zip code to location resolution."""
        geocoding_response = {
            'result': {
                'addressMatches': [
                    {
                        'coordinates': {'x': -74.0060, 'y': 40.7128},
                        'addressComponents': {
                            'city': 'New York',
                            'state': 'NY'
                        }
                    }
                ]
            }
        }
        
        self.mock_api_client.get.return_value = geocoding_response
        
        result = self.location_service.resolve_zip_code("10001")
        
        self.assertEqual(result.zip_code, "10001")
        self.assertAlmostEqual(result.latitude, 40.7128, places=4)
        self.assertAlmostEqual(result.longitude, -74.0060, places=4)
        self.assertEqual(result.city, "New York")
        self.assertEqual(result.state, "NY")
    
    def test_location_not_found_response(self):
        """Test location not found response."""
        geocoding_response = {
            'result': {
                'addressMatches': []  # No matches found
            }
        }
        
        self.mock_api_client.get.return_value = geocoding_response
        
        with self.assertRaises(LocationNotFoundError) as context:
            self.location_service.resolve_zip_code("00000")
        
        self.assertIn("No location found for zip code 00000", str(context.exception))
    
    def test_invalid_geocoding_response(self):
        """Test invalid geocoding API response."""
        invalid_response = {
            # Missing 'result' field
            'error': 'Invalid request'
        }
        
        self.mock_api_client.get.return_value = invalid_response
        
        with self.assertRaises(InvalidResponseError) as context:
            self.location_service.resolve_zip_code("12345")
        
        self.assertIn("Invalid geocoding response", str(context.exception))
    
    def test_partial_location_data_response(self):
        """Test response with partial location data."""
        geocoding_response = {
            'result': {
                'addressMatches': [
                    {
                        'coordinates': {'x': -74.0060, 'y': 40.7128},
                        'addressComponents': {
                            'city': 'New York'
                            # Missing 'state' field
                        }
                    }
                ]
            }
        }
        
        self.mock_api_client.get.return_value = geocoding_response
        
        result = self.location_service.resolve_zip_code("10001")
        
        self.assertEqual(result.city, "New York")
        self.assertEqual(result.state, "Unknown")  # Default value for missing state


class TestMockAPIResponsesErrorScenarios(unittest.TestCase):
    """Test various API error scenarios with mock responses."""
    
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
    
    def test_api_timeout_error(self):
        """Test API timeout error handling."""
        self.mock_api_client.get.side_effect = NetworkError("Request timed out. Please check your internet connection.")
        
        with self.assertRaises(NetworkError) as context:
            self.weather_service.get_current_weather(self.test_location)
        
        self.assertIn("timed out", str(context.exception))
    
    def test_api_rate_limit_error(self):
        """Test API rate limit error handling."""
        from weather_cli.services.api_client import RateLimitError
        self.mock_api_client.get.side_effect = RateLimitError("API rate limit exceeded. Please try again later.")
        
        with self.assertRaises(RateLimitError) as context:
            self.weather_service.get_current_weather(self.test_location)
        
        self.assertIn("rate limit exceeded", str(context.exception))
    
    def test_api_service_unavailable_error(self):
        """Test API service unavailable error handling."""
        self.mock_api_client.get.side_effect = ServiceUnavailableError("Weather service unavailable (HTTP 503): Service Unavailable")
        
        with self.assertRaises(ServiceUnavailableError) as context:
            self.weather_service.get_current_weather(self.test_location)
        
        self.assertIn("service unavailable", str(context.exception))
    
    def test_malformed_json_response(self):
        """Test malformed JSON response handling."""
        self.mock_api_client.get.side_effect = InvalidResponseError("Invalid JSON response format")
        
        with self.assertRaises(InvalidResponseError) as context:
            self.weather_service.get_current_weather(self.test_location)
        
        self.assertIn("Invalid JSON", str(context.exception))
    
    def test_missing_required_fields_response(self):
        """Test response with missing required fields."""
        # Mock Points API response missing required fields
        invalid_points_response = {
            'properties': {
                # Missing 'observationStations' field
                'forecast': 'https://api.weather.gov/gridpoints/OKX/32,34/forecast'
            }
        }
        
        self.mock_api_client.get.return_value = invalid_points_response
        
        with self.assertRaises(InvalidResponseError) as context:
            self.weather_service.get_current_weather(self.test_location)
        
        self.assertIn("No observation stations found for location", str(context.exception))


if __name__ == '__main__':
    unittest.main()