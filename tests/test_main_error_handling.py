"""Integration tests for main script error handling scenarios."""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
from io import StringIO
import subprocess
import os

# Import the main function and related components
import weather
from weather_cli.services.api_client import (
    NetworkError, ServiceUnavailableError, RateLimitError, InvalidResponseError
)
from weather_cli.services.location_service import LocationNotFoundError
from weather_cli.services.weather_service import WeatherDataNotFoundError
from weather_cli.config.config_manager import ConfigurationError
from weather_cli.models.data_models import Location, WeatherData, Advisory
from weather_cli.utils.error_handler import ErrorHandler, NetworkConnectivityChecker


class TestMainScriptErrorHandling(unittest.TestCase):
    """Test error handling in the main weather script."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_zip_code = "12345"
        self.test_location = Location(
            zip_code=self.test_zip_code,
            latitude=40.7128,
            longitude=-74.0060,
            city="Test City",
            state="TS"
        )
        self.test_weather_data = WeatherData(
            temperature_f=72.0,
            temperature_c=22.2,
            precipitation_probability=15,
            conditions="Clear",
            location="Test City, TS"
        )
    
    def test_network_connectivity_checker_integration(self):
        """Test network connectivity checking integration."""
        # Test that NetworkConnectivityChecker.diagnose_connectivity_issue works
        with patch('weather_cli.utils.error_handler.NetworkConnectivityChecker.is_connected') as mock_is_connected:
            mock_is_connected.return_value = False
            
            diagnostic = NetworkConnectivityChecker.diagnose_connectivity_issue()
            self.assertIn("No internet connection detected", diagnostic)
            self.assertIn("check your network connection", diagnostic)
    
    def test_get_zip_code_integration(self):
        """Test get_zip_code function integration."""
        # Test when no zip code is provided and no config exists
        with patch('weather.ConfigManager') as mock_config_manager:
            mock_config_manager.return_value.get_default_zip_code.return_value = None
            
            result = weather.get_zip_code(None)
            self.assertIsNone(result)
            
            # Test when zip code is provided via argument
            result = weather.get_zip_code("12345")
            self.assertEqual(result, "12345")
    
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.resolve_location')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_main_location_not_found_error(self, mock_exit, mock_stderr, mock_parser, 
                                         mock_get_zip, mock_resolve_location, mock_is_connected):
        """Test main script behavior when location is not found."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        mock_resolve_location.side_effect = LocationNotFoundError(f"Zip code {self.test_zip_code} not found")
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Run main function
        weather.main()
        
        # Verify error handling
        mock_exit.assert_called_once_with(5)
        output = mock_stderr.getvalue()
        self.assertIn(f"Zip code {self.test_zip_code} not found", output)
        self.assertIn("verify the zip code", output)
    
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.resolve_location')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_main_network_error(self, mock_exit, mock_stderr, mock_parser, 
                               mock_get_zip, mock_resolve_location, mock_is_connected):
        """Test main script behavior when network error occurs."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        mock_resolve_location.side_effect = NetworkError("Network connectivity error")
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Run main function
        weather.main()
        
        # Verify error handling
        mock_exit.assert_called_once_with(2)
        output = mock_stderr.getvalue()
        self.assertIn("Unable to connect to weather service", output)
        self.assertIn("check your internet connection", output)
    
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_weather_and_advisories_enhanced')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_main_service_unavailable_error(self, mock_exit, mock_stderr, mock_parser, 
                                          mock_get_zip, mock_get_weather, mock_is_connected):
        """Test main script behavior when service is unavailable."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        mock_get_weather.side_effect = ServiceUnavailableError("Weather service unavailable")
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Run main function
        weather.main()
        
        # Verify error handling
        mock_exit.assert_called_once_with(3)
        output = mock_stderr.getvalue()
        self.assertIn("temporarily unavailable", output)
        self.assertIn("try again later", output)
    
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_weather_and_advisories_enhanced')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_main_rate_limit_error(self, mock_exit, mock_stderr, mock_parser, 
                                 mock_get_zip, mock_get_weather, mock_is_connected):
        """Test main script behavior when rate limit is exceeded."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        mock_get_weather.side_effect = RateLimitError("API rate limit exceeded")
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Run main function
        weather.main()
        
        # Verify error handling
        mock_exit.assert_called_once_with(4)
        output = mock_stderr.getvalue()
        self.assertIn("Too many requests", output)
        self.assertIn("wait a moment", output)
    
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_weather_and_advisories_enhanced')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_main_no_data_available(self, mock_exit, mock_stderr, mock_parser, 
                                  mock_get_zip, mock_get_weather, mock_is_connected):
        """Test main script behavior when no data is available."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        mock_get_weather.return_value = (None, [], None)  # No weather data, no advisories
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Run main function
        weather.main()
        
        # Verify error handling
        mock_exit.assert_called_once_with(6)
        output = mock_stderr.getvalue()
        self.assertIn("Unable to retrieve weather data or advisories", output)
        self.assertIn(self.test_zip_code, output)
    
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_weather_and_advisories_enhanced')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.stdout', new_callable=StringIO)
    def test_main_partial_data_weather_only(self, mock_stdout, mock_stderr, mock_parser, 
                                          mock_get_zip, mock_get_weather, mock_is_connected):
        """Test main script behavior with partial data (weather only)."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        warning_message = "Weather advisories could not be retrieved.\nShowing weather data only."
        mock_get_weather.return_value = (self.test_weather_data, [], warning_message)
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Run main function
        weather.main()
        
        # Verify warning is printed and weather data is shown
        stderr_output = mock_stderr.getvalue()
        stdout_output = mock_stdout.getvalue()
        self.assertIn("Warning:", stderr_output)
        self.assertIn("advisories could not be retrieved", stderr_output)
        self.assertIn("72", stdout_output)  # Temperature should be in output
    
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_weather_and_advisories_enhanced')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.stdout', new_callable=StringIO)
    def test_main_partial_data_advisories_only(self, mock_stdout, mock_stderr, mock_parser, 
                                             mock_get_zip, mock_get_weather, mock_is_connected):
        """Test main script behavior with partial data (advisories only)."""
        # Setup mocks
        mock_is_connected.return_value = True
        mock_get_zip.return_value = self.test_zip_code
        test_advisory = Advisory(
            type="Heat Advisory",
            severity="Moderate",
            description="Hot weather expected",
            start_time=None,
            end_time=None,
            url="http://example.com/advisory"
        )
        warning_message = "Current weather data could not be retrieved.\nShowing weather advisories only."
        mock_get_weather.return_value = (None, [test_advisory], warning_message)
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = self.test_zip_code
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Run main function
        weather.main()
        
        # Verify warning is printed and advisory data is shown
        stderr_output = mock_stderr.getvalue()
        stdout_output = mock_stdout.getvalue()
        self.assertIn("Warning:", stderr_output)
        self.assertIn("weather data could not be retrieved", stderr_output)
        self.assertIn("Heat Advisory", stdout_output)  # Advisory should be in output
    
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_main_keyboard_interrupt(self, mock_exit, mock_stderr, mock_parser):
        """Test main script behavior when interrupted by user."""
        # Setup mocks
        mock_parser.return_value.parse_args.side_effect = KeyboardInterrupt()
        
        # Run main function
        weather.main()
        
        # Verify error handling
        mock_exit.assert_called_once_with(130)  # Standard SIGINT exit code
        output = mock_stderr.getvalue()
        self.assertIn("Operation cancelled by user", output)
    
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_main_unexpected_error(self, mock_exit, mock_stderr, mock_parser):
        """Test main script behavior with unexpected errors."""
        # Setup mocks
        mock_parser.return_value.parse_args.side_effect = RuntimeError("Unexpected error")
        
        # Run main function
        weather.main()
        
        # Verify error handling
        mock_exit.assert_called_once_with(8)
        output = mock_stderr.getvalue()
        self.assertIn("unexpected error occurred", output)
        self.assertIn("Unexpected error", output)


class TestConfigModeErrorHandling(unittest.TestCase):
    """Test error handling in configuration mode."""
    
    def test_error_handler_with_configuration_error(self):
        """Test error handler with configuration errors."""
        error = ConfigurationError("Config file corrupted")
        message, exit_code = ErrorHandler.handle_error(error)
        
        self.assertEqual(exit_code, 7)
        self.assertIn("Configuration file error", message)
        self.assertIn("Config file corrupted", message)
        self.assertIn("weather --config", message)
    
    def test_error_handler_with_invalid_zip_error(self):
        """Test error handler with invalid zip code errors."""
        error = ValueError("Invalid zip code format: invalid_zip")
        message, exit_code = ErrorHandler.handle_error(error, "invalid_zip")
        
        self.assertEqual(exit_code, 1)
        self.assertIn("Invalid zip code format", message)
        self.assertIn("invalid_zip", message)
        self.assertIn("5-digit", message)
    
    def test_validate_zip_code_input_error(self):
        """Test that validate_zip_code_input raises ValueError for invalid input."""
        from weather_cli.utils.input_validation import validate_zip_code_input
        
        with self.assertRaises(ValueError) as context:
            validate_zip_code_input("invalid_zip")
        
        self.assertIn("Invalid zip code format", str(context.exception))


class TestFallbackBehavior(unittest.TestCase):
    """Test fallback behavior for partial data scenarios."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_location = Location(
            zip_code="12345",
            latitude=40.7128,
            longitude=-74.0060,
            city="Test City",
            state="TS"
        )
        self.test_weather_data = WeatherData(
            temperature_f=72.0,
            temperature_c=22.2,
            precipitation_probability=15,
            conditions="Clear",
            location="Test City, TS"
        )
        self.test_advisory = Advisory(
            type="Heat Advisory",
            severity="Moderate",
            description="Hot weather expected",
            start_time=None,
            end_time=None,
            url="http://example.com/advisory"
        )
    
    @patch('weather.WeatherService')
    @patch('weather.AlertService')
    def test_fetch_weather_and_advisories_both_succeed(self, mock_alert_service, mock_weather_service):
        """Test fallback behavior when both services succeed."""
        # Setup mocks
        mock_weather_service.get_current_weather.return_value = self.test_weather_data
        mock_alert_service.get_active_advisories.return_value = [self.test_advisory]
        
        # Test the function
        weather_data, advisories = weather.fetch_weather_and_advisories_with_fallback(
            self.test_location, mock_weather_service, mock_alert_service
        )
        
        # Verify results
        self.assertEqual(weather_data, self.test_weather_data)
        self.assertEqual(len(advisories), 1)
        self.assertEqual(advisories[0], self.test_advisory)
    
    @patch('weather.WeatherService')
    @patch('weather.AlertService')
    def test_fetch_weather_and_advisories_weather_fails(self, mock_alert_service, mock_weather_service):
        """Test fallback behavior when weather service fails but alerts succeed."""
        # Setup mocks
        mock_weather_service.get_current_weather.side_effect = WeatherDataNotFoundError("No weather data")
        mock_alert_service.get_active_advisories.return_value = [self.test_advisory]
        
        # Test the function
        weather_data, advisories = weather.fetch_weather_and_advisories_with_fallback(
            self.test_location, mock_weather_service, mock_alert_service
        )
        
        # Verify results
        self.assertIsNone(weather_data)
        self.assertEqual(len(advisories), 1)
        self.assertEqual(advisories[0], self.test_advisory)
    
    @patch('weather.WeatherService')
    @patch('weather.AlertService')
    def test_fetch_weather_and_advisories_alerts_fail(self, mock_alert_service, mock_weather_service):
        """Test fallback behavior when alert service fails but weather succeeds."""
        # Setup mocks
        mock_weather_service.get_current_weather.return_value = self.test_weather_data
        mock_alert_service.get_active_advisories.side_effect = InvalidResponseError("No alerts data")
        
        # Test the function
        weather_data, advisories = weather.fetch_weather_and_advisories_with_fallback(
            self.test_location, mock_weather_service, mock_alert_service
        )
        
        # Verify results
        self.assertEqual(weather_data, self.test_weather_data)
        self.assertEqual(len(advisories), 0)
    
    @patch('weather.WeatherService')
    @patch('weather.AlertService')
    def test_fetch_weather_and_advisories_both_fail_network_error(self, mock_alert_service, mock_weather_service):
        """Test fallback behavior when both services fail with network errors."""
        # Setup mocks
        network_error = NetworkError("Network connectivity error")
        mock_weather_service.get_current_weather.side_effect = network_error
        mock_alert_service.get_active_advisories.side_effect = network_error
        
        # Test the function - should raise the network error
        with self.assertRaises(NetworkError):
            weather.fetch_weather_and_advisories_with_fallback(
                self.test_location, mock_weather_service, mock_alert_service
            )


if __name__ == '__main__':
    unittest.main()