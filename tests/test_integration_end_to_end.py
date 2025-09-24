"""Integration tests for end-to-end weather retrieval scenarios."""

import unittest
from unittest.mock import Mock, patch, MagicMock, call
import sys
from io import StringIO
import json
import time
from datetime import datetime, timezone

from weather_cli.models.data_models import Location, WeatherData, Advisory
from weather_cli.services.location_service import LocationService, LocationNotFoundError
from weather_cli.services.weather_service import WeatherService, WeatherDataNotFoundError
from weather_cli.services.alert_service import AlertService
from weather_cli.services.api_client import APIClient, NetworkError, ServiceUnavailableError, RateLimitError
from weather_cli.config.config_manager import ConfigManager
from weather_cli.formatters.output_formatter import OutputFormatter
import weather


class TestEndToEndWeatherRetrieval(unittest.TestCase):
    """Test complete end-to-end weather retrieval scenarios."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_zip_code = "12345"
        self.test_location = Location(
            zip_code=self.test_zip_code,
            latitude=40.7128,
            longitude=-74.0060,
            city="New York",
            state="NY"
        )
        self.test_weather_data = WeatherData(
            temperature_f=72.0,
            temperature_c=22.2,
            precipitation_probability=15,
            conditions="Clear",
            location="New York, NY"
        )
        self.test_advisory = Advisory(
            type="Heat Advisory",
            severity="Moderate",
            description="Hot weather expected",
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            url="http://example.com/advisory"
        )
    
    @patch('weather.LocationService')
    @patch('weather.WeatherService')
    @patch('weather.AlertService')
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stdout', new_callable=StringIO)
    def test_complete_successful_weather_retrieval(self, mock_stdout, mock_parser, 
                                                 mock_get_zip, mock_is_connected,
                                                 mock_alert_service, mock_weather_service, 
                                                 mock_location_service):
        """Test complete successful weather and advisory retrieval."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        
        # Mock argument parser
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Mock services
        mock_location_service.return_value.resolve_zip_code.return_value = self.test_location
        mock_weather_service.return_value.get_current_weather.return_value = self.test_weather_data
        mock_alert_service.return_value.get_active_advisories.return_value = [self.test_advisory]
        
        # Run main function
        weather.main()
        
        # Verify output contains weather data
        output = mock_stdout.getvalue()
        self.assertIn("72°F", output)  # Default is Fahrenheit
        self.assertIn("15%", output)
        self.assertIn("Clear", output)
        self.assertIn("Heat Advisory", output)
        self.assertIn("New York, NY", output)
    
    @patch('weather.LocationService')
    @patch('weather.WeatherService')
    @patch('weather.AlertService')
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stdout', new_callable=StringIO)
    @patch('sys.stderr', new_callable=StringIO)
    def test_weather_only_partial_success(self, mock_stderr, mock_stdout, mock_parser, 
                                        mock_get_zip, mock_is_connected,
                                        mock_alert_service, mock_weather_service, 
                                        mock_location_service):
        """Test scenario where only weather data is available."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Mock services - weather succeeds, alerts fail
        mock_location_service.return_value.resolve_zip_code.return_value = self.test_location
        mock_weather_service.return_value.get_current_weather.return_value = self.test_weather_data
        mock_alert_service.return_value.get_active_advisories.side_effect = NetworkError("Alert service unavailable")
        
        # Run main function
        weather.main()
        
        # Verify weather data is shown
        stdout_output = mock_stdout.getvalue()
        self.assertIn("72°F", stdout_output)
        self.assertIn("Clear", stdout_output)
        
        # Verify warning is shown
        stderr_output = mock_stderr.getvalue()
        self.assertIn("Warning:", stderr_output)
        self.assertIn("advisories could not be retrieved", stderr_output)
    
    @patch('weather.LocationService')
    @patch('weather.WeatherService')
    @patch('weather.AlertService')
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stdout', new_callable=StringIO)
    @patch('sys.stderr', new_callable=StringIO)
    def test_advisories_only_partial_success(self, mock_stderr, mock_stdout, mock_parser, 
                                           mock_get_zip, mock_is_connected,
                                           mock_alert_service, mock_weather_service, 
                                           mock_location_service):
        """Test scenario where only advisory data is available."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Mock services - alerts succeed, weather fails
        mock_location_service.return_value.resolve_zip_code.return_value = self.test_location
        mock_weather_service.return_value.get_current_weather.side_effect = WeatherDataNotFoundError("Weather data unavailable")
        mock_alert_service.return_value.get_active_advisories.return_value = [self.test_advisory]
        
        # Run main function
        weather.main()
        
        # Verify advisory data is shown
        stdout_output = mock_stdout.getvalue()
        self.assertIn("Heat Advisory", stdout_output)
        
        # Verify warning is shown
        stderr_output = mock_stderr.getvalue()
        self.assertIn("Warning:", stderr_output)
        self.assertIn("weather data could not be retrieved", stderr_output)
    
    @patch('weather.LocationService')
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_location_resolution_failure(self, mock_exit, mock_stderr, mock_parser, 
                                       mock_get_zip, mock_is_connected, mock_location_service):
        """Test handling of location resolution failure."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Mock location service failure
        mock_location_service.return_value.resolve_zip_code.side_effect = LocationNotFoundError(f"Zip code {self.test_zip_code} not found")
        
        # Run main function
        weather.main()
        
        # Verify error handling
        mock_exit.assert_called_once_with(5)
        stderr_output = mock_stderr.getvalue()
        self.assertIn(f"Zip code {self.test_zip_code} not found", stderr_output)
    
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.NetworkConnectivityChecker.diagnose_connectivity_issue')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_network_connectivity_failure(self, mock_exit, mock_stderr, mock_parser, 
                                        mock_get_zip, mock_diagnose, mock_is_connected):
        """Test handling of network connectivity failure."""
        # Setup mocks - ensure network check fails first
        mock_is_connected.return_value = False
        mock_diagnose.return_value = "No internet connection detected. Please check your network connection."
        mock_get_zip.return_value = self.test_zip_code
        
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Run main function
        weather.main()
        
        # Verify error handling - should exit with code 2 for network connectivity
        # The main function should exit early when network connectivity fails
        calls = mock_exit.call_args_list
        # Should have called exit(2) for network connectivity failure
        self.assertIn(call(2), calls)
        stderr_output = mock_stderr.getvalue()
        self.assertIn("No internet connection detected", stderr_output)


class TestConcurrentAPICallsIntegration(unittest.TestCase):
    """Test concurrent API calls for weather and advisories."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_location = Location(
            zip_code="12345",
            latitude=40.7128,
            longitude=-74.0060,
            city="New York",
            state="NY"
        )
    
    def test_concurrent_api_calls_both_succeed(self):
        """Test concurrent API calls when both succeed."""
        # Create mock services
        mock_weather_service = Mock()
        mock_alert_service = Mock()
        
        # Setup return values
        weather_data = WeatherData(
            temperature_f=72.0,
            temperature_c=22.2,
            precipitation_probability=15,
            conditions="Clear",
            location="New York, NY"
        )
        advisory = Advisory(
            type="Heat Advisory",
            severity="Moderate",
            description="Hot weather expected",
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            url="http://example.com/advisory"
        )
        
        mock_weather_service.get_current_weather.return_value = weather_data
        mock_alert_service.get_active_advisories.return_value = [advisory]
        
        # Test concurrent execution
        start_time = time.time()
        result_weather, result_advisories = weather.fetch_weather_and_advisories_with_fallback(
            self.test_location, mock_weather_service, mock_alert_service
        )
        end_time = time.time()
        
        # Verify results
        self.assertEqual(result_weather, weather_data)
        self.assertEqual(len(result_advisories), 1)
        self.assertEqual(result_advisories[0], advisory)
        
        # Verify both services were called
        mock_weather_service.get_current_weather.assert_called_once_with(self.test_location)
        mock_alert_service.get_active_advisories.assert_called_once_with(self.test_location)
        
        # Execution should be reasonably fast (concurrent)
        self.assertLess(end_time - start_time, 1.0)
    
    def test_concurrent_api_calls_weather_fails(self):
        """Test concurrent API calls when weather service fails."""
        mock_weather_service = Mock()
        mock_alert_service = Mock()
        
        # Setup weather service to fail
        mock_weather_service.get_current_weather.side_effect = WeatherDataNotFoundError("Weather data unavailable")
        
        # Setup alert service to succeed
        advisory = Advisory(
            type="Heat Advisory",
            severity="Moderate",
            description="Hot weather expected",
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            url="http://example.com/advisory"
        )
        mock_alert_service.get_active_advisories.return_value = [advisory]
        
        # Test concurrent execution
        result_weather, result_advisories = weather.fetch_weather_and_advisories_with_fallback(
            self.test_location, mock_weather_service, mock_alert_service
        )
        
        # Verify results
        self.assertIsNone(result_weather)
        self.assertEqual(len(result_advisories), 1)
        self.assertEqual(result_advisories[0], advisory)
    
    def test_concurrent_api_calls_both_fail_network_error(self):
        """Test concurrent API calls when both fail with network errors."""
        mock_weather_service = Mock()
        mock_alert_service = Mock()
        
        # Setup both services to fail with network errors
        network_error = NetworkError("Network connectivity error")
        mock_weather_service.get_current_weather.side_effect = network_error
        mock_alert_service.get_active_advisories.side_effect = network_error
        
        # Test concurrent execution - should raise network error
        with self.assertRaises(NetworkError):
            weather.fetch_weather_and_advisories_with_fallback(
                self.test_location, mock_weather_service, mock_alert_service
            )


class TestConfigurationIntegration(unittest.TestCase):
    """Test configuration integration scenarios."""
    
    @patch('weather.ConfigManager')
    @patch('weather.WeatherArgumentParser')
    @patch('builtins.input')
    @patch('sys.stdout', new_callable=StringIO)
    def test_config_mode_set_default_zip(self, mock_stdout, mock_input, mock_parser, mock_config_manager):
        """Test setting default zip code in config mode."""
        # Setup mocks
        mock_args = Mock()
        mock_args.config = True
        mock_parser.return_value.parse_args.return_value = mock_args
        
        mock_config_manager.return_value.get_default_zip_code.return_value = None
        mock_input.return_value = "12345"
        
        # Run main function
        weather.main()
        
        # Verify configuration was updated
        mock_config_manager.return_value.update_default_zip_code.assert_called_once_with("12345")
        
        # Verify output
        output = mock_stdout.getvalue()
        self.assertIn("Weather CLI Configuration", output)
        self.assertIn("Default zip code set to: 12345", output)
    
    @patch('weather.ConfigManager')
    @patch('weather.WeatherArgumentParser')
    @patch('builtins.input')
    @patch('sys.stdout', new_callable=StringIO)
    def test_config_mode_cancel_configuration(self, mock_stdout, mock_input, mock_parser, mock_config_manager):
        """Test cancelling configuration."""
        # Setup mocks
        mock_args = Mock()
        mock_args.config = True
        mock_parser.return_value.parse_args.return_value = mock_args
        
        mock_config_manager.return_value.get_default_zip_code.return_value = "54321"
        mock_input.return_value = ""  # Empty input to cancel
        
        # Run main function
        weather.main()
        
        # Verify configuration was not updated
        mock_config_manager.return_value.update_default_zip_code.assert_not_called()
        
        # Verify output
        output = mock_stdout.getvalue()
        self.assertIn("Current default zip code: 54321", output)
        self.assertIn("Configuration cancelled", output)


class TestOutputFormattingIntegration(unittest.TestCase):
    """Test output formatting integration."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.weather_data = WeatherData(
            temperature_f=72.0,
            temperature_c=22.2,
            precipitation_probability=15,
            conditions="Clear",
            location="New York, NY"
        )
        self.advisory = Advisory(
            type="Heat Advisory",
            severity="Moderate",
            description="Hot weather expected",
            start_time=datetime.now(timezone.utc),
            end_time=datetime.now(timezone.utc),
            url="http://example.com/advisory"
        )
        self.output_formatter = OutputFormatter()
    
    def test_complete_weather_report_formatting(self):
        """Test formatting of complete weather report with advisories."""
        report = self.output_formatter.format_complete_weather_report(
            self.weather_data, [self.advisory], "12345"
        )
        
        # Verify weather data is included
        self.assertIn("72°F", report)  # Default is Fahrenheit
        self.assertIn("15%", report)
        self.assertIn("Clear", report)
        
        # Verify advisory data is included
        self.assertIn("Heat Advisory", report)
        self.assertIn("Moderate", report)
        self.assertIn("Hot weather expected", report)
        
        # Verify location is included
        self.assertIn("New York, NY", report)
    
    def test_weather_only_formatting(self):
        """Test formatting of weather-only report."""
        report = self.output_formatter.format_weather_only(self.weather_data)
        
        # Verify weather data is included
        self.assertIn("72°F", report)  # Default is Fahrenheit
        self.assertIn("15%", report)
        self.assertIn("Clear", report)
        self.assertIn("New York, NY", report)
        
        # Verify no advisory section
        self.assertNotIn("Advisory", report)
    
    def test_advisories_only_formatting(self):
        """Test formatting of advisories-only report."""
        report = self.output_formatter.format_advisories_only([self.advisory], "12345")
        
        # Verify advisory data is included
        self.assertIn("Heat Advisory", report)
        self.assertIn("Moderate", report)
        self.assertIn("Hot weather expected", report)
        self.assertIn("12345", report)
        
        # Verify no weather data section
        self.assertNotIn("Temperature", report)
        self.assertNotIn("°F", report)


if __name__ == '__main__':
    unittest.main()