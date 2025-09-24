"""Performance tests for timeout and response time requirements."""

import unittest
from unittest.mock import Mock, patch, MagicMock
import time
import threading
from urllib.error import URLError
import concurrent.futures

from weather_cli.services.api_client import APIClient, NetworkError, ServiceUnavailableError
from weather_cli.services.location_service import LocationService
from weather_cli.services.weather_service import WeatherService
from weather_cli.services.alert_service import AlertService
from weather_cli.models.data_models import Location, WeatherData, Advisory
import weather


class TestAPIClientPerformance(unittest.TestCase):
    """Test API client performance and timeout behavior."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = APIClient(timeout=5, max_retries=2, retry_delay=0.1)
        self.test_url = "https://api.example.com/test"
    
    def test_timeout_enforcement_maximum_30_seconds(self):
        """Test that timeout is enforced with maximum of 30 seconds."""
        # Test various timeout values
        test_cases = [
            (5, 5),      # Normal timeout
            (15, 15),    # Medium timeout
            (30, 30),    # Maximum allowed timeout
            (45, 30),    # Should be capped at 30
            (60, 30),    # Should be capped at 30
            (100, 30),   # Should be capped at 30
        ]
        
        for requested_timeout, expected_timeout in test_cases:
            with self.subTest(requested=requested_timeout):
                client = APIClient(timeout=requested_timeout)
                self.assertEqual(client.timeout, expected_timeout)
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_request_timeout_behavior(self, mock_urlopen):
        """Test that requests actually timeout within expected time."""
        # Simulate a slow response that should timeout
        def slow_response(*args, **kwargs):
            time.sleep(6)  # Sleep longer than timeout
            return Mock()
        
        mock_urlopen.side_effect = slow_response
        
        start_time = time.time()
        
        with self.assertRaises(NetworkError):
            self.client.get(self.test_url)
        
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # Should timeout within reasonable time (allowing some overhead)
        self.assertLess(elapsed_time, 7.0)  # 5 second timeout + 2 second overhead
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_retry_timing_performance(self, mock_urlopen):
        """Test retry timing and exponential backoff performance."""
        # Setup to fail twice, then succeed
        mock_urlopen.side_effect = [
            URLError("Connection refused"),
            URLError("Connection refused"),
            self._create_mock_response({"success": True})
        ]
        
        start_time = time.time()
        
        result = self.client.get(self.test_url)
        
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # Should complete with retries in reasonable time
        # Expected: initial request + 0.1s delay + retry + 0.2s delay + retry
        # Total expected: ~0.3s + request overhead
        self.assertLess(elapsed_time, 2.0)  # Allow generous overhead
        self.assertGreater(elapsed_time, 0.25)  # Should take at least retry delays
        
        self.assertEqual(result, {"success": True})
        self.assertEqual(mock_urlopen.call_count, 3)
    
    @patch('weather_cli.services.api_client.urlopen')
    @patch('weather_cli.services.api_client.time.sleep')
    def test_exponential_backoff_timing(self, mock_sleep, mock_urlopen):
        """Test exponential backoff delay calculation."""
        # Setup to fail multiple times
        mock_urlopen.side_effect = [
            URLError("Connection refused"),
            URLError("Connection refused"),
            URLError("Connection refused")
        ]
        
        with self.assertRaises(NetworkError):
            self.client.get(self.test_url)
        
        # Verify sleep was called with correct delays
        self.assertEqual(mock_sleep.call_count, 2)  # 2 retries = 2 sleep calls
        
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        self.assertEqual(sleep_calls[0], 0.1)  # First retry delay
        self.assertEqual(sleep_calls[1], 0.2)  # Second retry delay (doubled)
    
    def _create_mock_response(self, data):
        """Helper method to create mock HTTP response."""
        import json
        mock_response = Mock()
        mock_response.status = 200
        mock_response.read.return_value = json.dumps(data).encode('utf-8')
        mock_response.__enter__ = Mock(return_value=mock_response)
        mock_response.__exit__ = Mock(return_value=None)
        return mock_response


class TestServicePerformance(unittest.TestCase):
    """Test service layer performance requirements."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_location = Location(
            zip_code="12345",
            latitude=40.7128,
            longitude=-74.0060,
            city="New York",
            state="NY"
        )
    
    @patch('weather_cli.services.api_client.APIClient')
    def test_location_service_performance(self, mock_api_client_class):
        """Test location service performance."""
        # Setup mock API client
        mock_api_client = Mock()
        mock_api_client_class.return_value = mock_api_client
        
        # Mock geocoding response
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
        mock_api_client.get.return_value = geocoding_response
        
        location_service = LocationService()
        
        start_time = time.time()
        result = location_service.resolve_zip_code("12345")
        end_time = time.time()
        
        elapsed_time = end_time - start_time
        
        # Should complete quickly (under 1 second for mocked response)
        self.assertLess(elapsed_time, 1.0)
        self.assertEqual(result.zip_code, "12345")
        self.assertEqual(result.city, "New York")
        self.assertEqual(result.state, "NY")
    
    @patch('weather_cli.services.api_client.APIClient')
    def test_weather_service_performance(self, mock_api_client_class):
        """Test weather service performance."""
        # Setup mock API client
        mock_api_client = Mock()
        mock_api_client_class.return_value = mock_api_client
        
        # Mock API responses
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
                'temperature': {'value': 22.2},
                'textDescription': 'Clear',
                'precipitationLastHour': {'value': 0.0}
            }
        }
        
        mock_api_client.get.side_effect = [
            points_response,
            stations_response,
            observations_response
        ]
        
        weather_service = WeatherService()
        
        start_time = time.time()
        result = weather_service.get_current_weather(self.test_location)
        end_time = time.time()
        
        elapsed_time = end_time - start_time
        
        # Should complete quickly (under 2 seconds for mocked responses)
        self.assertLess(elapsed_time, 2.0)
        self.assertIsInstance(result, WeatherData)
        self.assertEqual(result.conditions, "Clear")
    
    @patch('weather_cli.services.api_client.APIClient')
    def test_alert_service_performance(self, mock_api_client_class):
        """Test alert service performance."""
        # Setup mock API client
        mock_api_client = Mock()
        mock_api_client_class.return_value = mock_api_client
        
        # Mock alerts response
        alerts_response = {
            'features': [
                {
                    'properties': {
                        'event': 'Heat Advisory',
                        'severity': 'Moderate',
                        'description': 'Hot weather expected',
                        'onset': '2024-07-15T12:00:00-04:00',
                        'expires': '2024-07-15T20:00:00-04:00',
                        'web': 'https://forecast.weather.gov/showsigwx.php?warnzone=NYZ072'
                    }
                }
            ]
        }
        mock_api_client.get.return_value = alerts_response
        
        alert_service = AlertService()
        
        start_time = time.time()
        result = alert_service.get_active_advisories(self.test_location)
        end_time = time.time()
        
        elapsed_time = end_time - start_time
        
        # Should complete quickly (under 1 second for mocked response)
        self.assertLess(elapsed_time, 1.0)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].type, "Heat Advisory")


class TestConcurrentAPICallsPerformance(unittest.TestCase):
    """Test performance of concurrent API calls."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_location = Location(
            zip_code="12345",
            latitude=40.7128,
            longitude=-74.0060,
            city="New York",
            state="NY"
        )
    
    def test_concurrent_weather_and_alerts_performance(self):
        """Test that concurrent API calls improve performance."""
        # Create mock services with artificial delays
        mock_weather_service = Mock()
        mock_alert_service = Mock()
        
        def slow_weather_call(*args, **kwargs):
            time.sleep(0.5)  # Simulate 500ms API call
            return WeatherData(
                temperature_f=72.0,
                temperature_c=22.2,
                precipitation_probability=15,
                conditions="Clear",
                location="New York, NY"
            )
        
        def slow_alert_call(*args, **kwargs):
            time.sleep(0.5)  # Simulate 500ms API call
            return [Advisory(
                type="Heat Advisory",
                severity="Moderate",
                description="Hot weather expected",
                start_time=None,
                end_time=None,
                url="http://example.com/advisory"
            )]
        
        mock_weather_service.get_current_weather.side_effect = slow_weather_call
        mock_alert_service.get_active_advisories.side_effect = slow_alert_call
        
        # Test concurrent execution
        start_time = time.time()
        weather_data, advisories = weather.fetch_weather_and_advisories_with_fallback(
            self.test_location, mock_weather_service, mock_alert_service
        )
        end_time = time.time()
        
        elapsed_time = end_time - start_time
        
        # Concurrent execution should be faster than sequential (0.5 + 0.5 = 1.0s)
        # Should complete in approximately 0.5s (the longer of the two calls)
        self.assertLess(elapsed_time, 0.8)  # Allow some overhead
        self.assertGreater(elapsed_time, 0.4)  # Should take at least the time of one call
        
        # Verify both results were obtained
        self.assertIsNotNone(weather_data)
        self.assertEqual(len(advisories), 1)
    
    def test_concurrent_calls_with_different_timing(self):
        """Test concurrent calls where one takes longer than the other."""
        mock_weather_service = Mock()
        mock_alert_service = Mock()
        
        def fast_weather_call(*args, **kwargs):
            time.sleep(0.1)  # Fast call
            return WeatherData(
                temperature_f=72.0,
                temperature_c=22.2,
                precipitation_probability=15,
                conditions="Clear",
                location="New York, NY"
            )
        
        def slow_alert_call(*args, **kwargs):
            time.sleep(0.7)  # Slow call
            return []
        
        mock_weather_service.get_current_weather.side_effect = fast_weather_call
        mock_alert_service.get_active_advisories.side_effect = slow_alert_call
        
        start_time = time.time()
        weather_data, advisories = weather.fetch_weather_and_advisories_with_fallback(
            self.test_location, mock_weather_service, mock_alert_service
        )
        end_time = time.time()
        
        elapsed_time = end_time - start_time
        
        # Should complete in approximately the time of the slower call
        self.assertLess(elapsed_time, 0.9)  # Allow overhead
        self.assertGreater(elapsed_time, 0.6)  # Should take at least the slow call time
        
        self.assertIsNotNone(weather_data)
        self.assertEqual(len(advisories), 0)


class TestEndToEndPerformanceRequirements(unittest.TestCase):
    """Test end-to-end performance requirements."""
    
    @patch('weather.LocationService')
    @patch('weather.WeatherService')
    @patch('weather.AlertService')
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    def test_main_script_performance_under_10_seconds(self, mock_parser, mock_get_zip, 
                                                     mock_is_connected, mock_alert_service,
                                                     mock_weather_service, mock_location_service):
        """Test that main script completes within 10 seconds (requirement 6.1)."""
        # Setup mocks for successful execution
        mock_is_connected.return_value = True
        mock_get_zip.return_value = "12345"
        
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = "12345"
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Mock services with realistic delays
        def location_call(*args, **kwargs):
            time.sleep(0.2)  # 200ms for location resolution
            return Location(
                zip_code="12345",
                latitude=40.7128,
                longitude=-74.0060,
                city="New York",
                state="NY"
            )
        
        def weather_call(*args, **kwargs):
            time.sleep(0.3)  # 300ms for weather data
            return WeatherData(
                temperature_f=72.0,
                temperature_c=22.2,
                precipitation_probability=15,
                conditions="Clear",
                location="New York, NY"
            )
        
        def alert_call(*args, **kwargs):
            time.sleep(0.2)  # 200ms for alerts
            return []
        
        mock_location_service.return_value.resolve_zip_code.side_effect = location_call
        mock_weather_service.return_value.get_current_weather.side_effect = weather_call
        mock_alert_service.return_value.get_active_advisories.side_effect = alert_call
        
        # Test main script performance
        start_time = time.time()
        
        with patch('sys.stdout'):  # Suppress output
            weather.main()
        
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # Should complete well under 10 seconds (requirement 6.1)
        self.assertLess(elapsed_time, 10.0)
        # With concurrent calls, should complete in under 1 second
        self.assertLess(elapsed_time, 1.0)
    
    @patch('weather.LocationService')
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr')
    @patch('sys.exit')
    def test_timeout_handling_within_30_seconds(self, mock_exit, mock_stderr, mock_parser, 
                                               mock_get_zip, mock_is_connected, mock_location_service):
        """Test that timeouts are handled within 30 seconds maximum (requirement 6.3)."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = "12345"
        
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = "12345"
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Mock location service to timeout
        def timeout_call(*args, **kwargs):
            time.sleep(2)  # Simulate a call that takes 2 seconds
            raise NetworkError("Request timed out. Please check your internet connection.")
        
        mock_location_service.return_value.resolve_zip_code.side_effect = timeout_call
        
        start_time = time.time()
        
        weather.main()
        
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # Should handle timeout and exit within reasonable time
        self.assertLess(elapsed_time, 5.0)  # Much less than 30 second maximum
        mock_exit.assert_called_once_with(2)  # Network error exit code


class TestMemoryAndResourceUsage(unittest.TestCase):
    """Test memory usage and resource efficiency (requirement 6.2)."""
    
    def test_api_client_memory_efficiency(self):
        """Test that API client doesn't hold excessive memory."""
        import gc
        import sys
        
        # Get initial memory usage (approximate)
        gc.collect()
        initial_objects = len(gc.get_objects())
        
        # Create and use API client
        client = APIClient(timeout=5)
        
        # Simulate multiple requests
        with patch('weather_cli.services.api_client.urlopen') as mock_urlopen:
            mock_response = Mock()
            mock_response.status = 200
            mock_response.read.return_value = b'{"test": "data"}'
            mock_response.__enter__ = Mock(return_value=mock_response)
            mock_response.__exit__ = Mock(return_value=None)
            mock_urlopen.return_value = mock_response
            
            # Make multiple requests
            for i in range(10):
                client.get(f"https://api.example.com/test{i}")
        
        # Clean up and check memory
        del client
        gc.collect()
        final_objects = len(gc.get_objects())
        
        # Memory usage should not grow excessively
        object_growth = final_objects - initial_objects
        self.assertLess(object_growth, 100)  # Allow some growth but not excessive
    
    def test_service_object_cleanup(self):
        """Test that service objects are properly cleaned up."""
        import gc
        
        gc.collect()
        initial_objects = len(gc.get_objects())
        
        # Create services
        location_service = LocationService()
        weather_service = WeatherService()
        alert_service = AlertService()
        
        # Use services with mocked responses
        with patch.object(location_service, 'api_client') as mock_location_client, \
             patch.object(weather_service, 'api_client') as mock_weather_client, \
             patch.object(alert_service, 'api_client') as mock_alert_client:
            
            # Mock responses
            mock_location_client.get.return_value = {
                'result': {'addressMatches': []}
            }
            mock_weather_client.get.return_value = {
                'properties': {'observationStations': 'test'}
            }
            mock_alert_client.get.return_value = {
                'features': []
            }
            
            # Use services
            try:
                location_service.resolve_zip_code("12345")
            except:
                pass  # Expected to fail with mock data
        
        # Clean up
        del location_service, weather_service, alert_service
        gc.collect()
        final_objects = len(gc.get_objects())
        
        # Should not have significant memory leaks
        object_growth = final_objects - initial_objects
        self.assertLess(object_growth, 50)


class TestStressAndLoadTesting(unittest.TestCase):
    """Test system behavior under stress conditions."""
    
    def test_multiple_concurrent_requests(self):
        """Test handling multiple concurrent requests."""
        def make_concurrent_request():
            """Simulate a concurrent request."""
            mock_weather_service = Mock()
            mock_alert_service = Mock()
            
            # Add small delay to simulate real API calls
            def delayed_weather(*args, **kwargs):
                time.sleep(0.1)
                return WeatherData(
                    temperature_f=72.0,
                    temperature_c=22.2,
                    precipitation_probability=15,
                    conditions="Clear",
                    location="Test City, TS"
                )
            
            def delayed_alerts(*args, **kwargs):
                time.sleep(0.1)
                return []
            
            mock_weather_service.get_current_weather.side_effect = delayed_weather
            mock_alert_service.get_active_advisories.side_effect = delayed_alerts
            
            test_location = Location(
                zip_code="12345",
                latitude=40.7128,
                longitude=-74.0060,
                city="Test City",
                state="TS"
            )
            
            return weather.fetch_weather_and_advisories_with_fallback(
                test_location, mock_weather_service, mock_alert_service
            )
        
        # Run multiple concurrent requests
        start_time = time.time()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_concurrent_request) for _ in range(5)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        end_time = time.time()
        elapsed_time = end_time - start_time
        
        # All requests should complete successfully
        self.assertEqual(len(results), 5)
        for weather_data, advisories in results:
            self.assertIsNotNone(weather_data)
            self.assertEqual(len(advisories), 0)
        
        # Should complete in reasonable time (concurrent execution)
        self.assertLess(elapsed_time, 1.0)  # Much faster than 5 * 0.2s = 1.0s sequential


if __name__ == '__main__':
    unittest.main()