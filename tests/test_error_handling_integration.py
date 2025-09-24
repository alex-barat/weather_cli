"""Integration tests for comprehensive error handling scenarios."""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
from io import StringIO
import socket

from weather_cli.utils.error_handler import ErrorHandler, NetworkConnectivityChecker
from weather_cli.services.api_client import (
    NetworkError, ServiceUnavailableError, RateLimitError, InvalidResponseError
)
from weather_cli.services.location_service import LocationNotFoundError
from weather_cli.services.weather_service import WeatherDataNotFoundError
from weather_cli.config.config_manager import ConfigurationError


class TestErrorHandlerIntegration(unittest.TestCase):
    """Test comprehensive error handling scenarios."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_zip_code = "12345"
        self.test_location = "Test City, TS"
    
    def test_handle_network_timeout_error(self):
        """Test handling of network timeout errors."""
        error = NetworkError("Request timed out. Please check your internet connection.")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code)
        
        self.assertEqual(exit_code, 2)
        self.assertIn("Request timed out", message)
        self.assertIn("check your internet connection", message)
    
    def test_handle_dns_resolution_error(self):
        """Test handling of DNS resolution errors."""
        error = NetworkError("Unable to resolve hostname. Please check your internet connection.")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code)
        
        self.assertEqual(exit_code, 2)
        self.assertIn("resolve weather service hostname", message)
        self.assertIn("DNS settings", message)
    
    def test_handle_general_network_error(self):
        """Test handling of general network connectivity errors."""
        error = NetworkError("Network connectivity error")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code)
        
        self.assertEqual(exit_code, 2)
        self.assertIn("Unable to connect to weather service", message)
        self.assertIn("check your internet connection", message)
    
    def test_handle_service_unavailable_error(self):
        """Test handling of service unavailable errors."""
        error = ServiceUnavailableError("Weather service unavailable (HTTP 503): Service Unavailable")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code)
        
        self.assertEqual(exit_code, 3)
        self.assertIn("temporarily unavailable", message)
        self.assertIn("try again later", message)
    
    def test_handle_rate_limit_error(self):
        """Test handling of rate limit errors."""
        error = RateLimitError("API rate limit exceeded. Please try again later.")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code)
        
        self.assertEqual(exit_code, 4)
        self.assertIn("Too many requests", message)
        self.assertIn("wait a moment", message)
    
    def test_handle_location_not_found_error(self):
        """Test handling of location not found errors."""
        error = LocationNotFoundError(f"Zip code {self.test_zip_code} not found")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code)
        
        self.assertEqual(exit_code, 5)
        self.assertIn(f"Zip code {self.test_zip_code} not found", message)
        self.assertIn("verify the zip code", message)
    
    def test_handle_weather_data_not_found_error(self):
        """Test handling of weather data not found errors."""
        error = WeatherDataNotFoundError(f"Weather data not available for {self.test_location}")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code, self.test_location)
        
        self.assertEqual(exit_code, 6)
        self.assertIn("Weather data not available", message)
        self.assertIn("nearby weather station", message)
    
    def test_handle_configuration_error(self):
        """Test handling of configuration errors."""
        error = ConfigurationError("Invalid configuration file format")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code)
        
        self.assertEqual(exit_code, 7)
        self.assertIn("Configuration file error", message)
        self.assertIn("weather --config", message)
    
    def test_handle_invalid_zip_format_error(self):
        """Test handling of invalid zip code format errors."""
        error = ValueError("Invalid zip code format: invalid_zip")
        message, exit_code = ErrorHandler.handle_error(error, "invalid_zip")
        
        self.assertEqual(exit_code, 1)
        self.assertIn("Invalid zip code format", message)
        self.assertIn("5-digit", message)
        self.assertIn("5+4 format", message)
    
    def test_handle_invalid_response_location_error(self):
        """Test handling of invalid response errors related to location."""
        error = InvalidResponseError("Location not found for the specified coordinates")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code)
        
        self.assertEqual(exit_code, 5)
        self.assertIn(f"Zip code {self.test_zip_code} not found", message)
    
    def test_handle_invalid_response_other_error(self):
        """Test handling of other invalid response errors."""
        error = InvalidResponseError("Invalid JSON response format")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code)
        
        self.assertEqual(exit_code, 8)
        self.assertIn("unexpected error occurred", message)
        self.assertIn("Invalid JSON response format", message)
    
    def test_handle_unexpected_error(self):
        """Test handling of unexpected errors."""
        error = RuntimeError("Unexpected runtime error")
        message, exit_code = ErrorHandler.handle_error(error, self.test_zip_code)
        
        self.assertEqual(exit_code, 8)
        self.assertIn("unexpected error occurred", message)
        self.assertIn("Unexpected runtime error", message)
    
    def test_get_partial_data_message_weather_only(self):
        """Test partial data message when only weather data is available."""
        message = ErrorHandler.get_partial_data_message(has_weather=True, has_advisories=False)
        
        self.assertIsNotNone(message)
        self.assertIn("Weather advisories could not be retrieved", message)
        self.assertIn("weather data only", message)
    
    def test_get_partial_data_message_advisories_only(self):
        """Test partial data message when only advisory data is available."""
        message = ErrorHandler.get_partial_data_message(has_weather=False, has_advisories=True)
        
        self.assertIsNotNone(message)
        self.assertIn("Current weather data could not be retrieved", message)
        self.assertIn("advisories only", message)
    
    def test_get_partial_data_message_both_available(self):
        """Test partial data message when both data types are available."""
        message = ErrorHandler.get_partial_data_message(has_weather=True, has_advisories=True)
        
        self.assertIsNone(message)
    
    def test_get_partial_data_message_none_available(self):
        """Test partial data message when no data is available."""
        message = ErrorHandler.get_partial_data_message(has_weather=False, has_advisories=False)
        
        self.assertIsNone(message)
    
    @patch('sys.stderr', new_callable=StringIO)
    def test_print_warning(self, mock_stderr):
        """Test printing warning messages."""
        test_message = "This is a test warning"
        ErrorHandler.print_warning(test_message)
        
        output = mock_stderr.getvalue()
        self.assertIn("Warning:", output)
        self.assertIn(test_message, output)
    
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_print_error_and_exit(self, mock_exit, mock_stderr):
        """Test printing error and exiting with correct code."""
        error = NetworkError("Test network error")
        ErrorHandler.print_error_and_exit(error, self.test_zip_code)
        
        output = mock_stderr.getvalue()
        self.assertIn("Unable to connect to weather service", output)
        mock_exit.assert_called_once_with(2)


class TestNetworkConnectivityChecker(unittest.TestCase):
    """Test network connectivity checking functionality."""
    
    @patch('socket.create_connection')
    def test_is_connected_success(self, mock_create_connection):
        """Test successful network connectivity check."""
        mock_create_connection.return_value = MagicMock()
        
        result = NetworkConnectivityChecker.is_connected()
        
        self.assertTrue(result)
        mock_create_connection.assert_called_once_with(("8.8.8.8", 53), timeout=5)
    
    @patch('socket.create_connection')
    def test_is_connected_failure(self, mock_create_connection):
        """Test failed network connectivity check."""
        mock_create_connection.side_effect = socket.error("Network unreachable")
        
        result = NetworkConnectivityChecker.is_connected()
        
        self.assertFalse(result)
    
    @patch('socket.gethostbyname')
    def test_check_dns_resolution_success(self, mock_gethostbyname):
        """Test successful DNS resolution check."""
        mock_gethostbyname.return_value = "192.0.2.1"
        
        result = NetworkConnectivityChecker.check_dns_resolution("api.weather.gov")
        
        self.assertTrue(result)
        mock_gethostbyname.assert_called_once_with("api.weather.gov")
    
    @patch('socket.gethostbyname')
    def test_check_dns_resolution_failure(self, mock_gethostbyname):
        """Test failed DNS resolution check."""
        mock_gethostbyname.side_effect = socket.gaierror("Name resolution failed")
        
        result = NetworkConnectivityChecker.check_dns_resolution("api.weather.gov")
        
        self.assertFalse(result)
    
    @patch.object(NetworkConnectivityChecker, 'is_connected')
    @patch.object(NetworkConnectivityChecker, 'check_dns_resolution')
    def test_diagnose_connectivity_no_internet(self, mock_dns_check, mock_is_connected):
        """Test connectivity diagnosis when no internet connection."""
        mock_is_connected.return_value = False
        mock_dns_check.return_value = False
        
        result = NetworkConnectivityChecker.diagnose_connectivity_issue()
        
        self.assertIn("No internet connection detected", result)
        self.assertIn("check your network connection", result)
    
    @patch.object(NetworkConnectivityChecker, 'is_connected')
    @patch.object(NetworkConnectivityChecker, 'check_dns_resolution')
    def test_diagnose_connectivity_dns_failure(self, mock_dns_check, mock_is_connected):
        """Test connectivity diagnosis when DNS resolution fails."""
        mock_is_connected.return_value = True
        mock_dns_check.return_value = False
        
        result = NetworkConnectivityChecker.diagnose_connectivity_issue()
        
        self.assertIn("DNS resolution failed", result)
        self.assertIn("check your DNS settings", result)
    
    @patch.object(NetworkConnectivityChecker, 'is_connected')
    @patch.object(NetworkConnectivityChecker, 'check_dns_resolution')
    def test_diagnose_connectivity_service_issue(self, mock_dns_check, mock_is_connected):
        """Test connectivity diagnosis when network is fine but service unavailable."""
        mock_is_connected.return_value = True
        mock_dns_check.return_value = True
        
        result = NetworkConnectivityChecker.diagnose_connectivity_issue()
        
        self.assertIn("Network connectivity appears normal", result)
        self.assertIn("weather service may be temporarily unavailable", result)


class TestErrorHandlingScenarios(unittest.TestCase):
    """Test various error handling scenarios in realistic contexts."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_zip_code = "12345"
    
    def test_error_message_templates_completeness(self):
        """Test that all error message templates are properly defined."""
        required_templates = [
            'network_connectivity',
            'network_timeout',
            'dns_resolution',
            'service_unavailable',
            'rate_limit',
            'location_not_found',
            'weather_data_unavailable',
            'invalid_zip_format',
            'configuration_error',
            'partial_data_weather_only',
            'partial_data_advisories_only',
            'no_data_available',
            'unexpected_error'
        ]
        
        for template in required_templates:
            self.assertIn(template, ErrorHandler.ERROR_MESSAGES)
            self.assertIsInstance(ErrorHandler.ERROR_MESSAGES[template], str)
            self.assertGreater(len(ErrorHandler.ERROR_MESSAGES[template]), 0)
    
    def test_error_message_formatting(self):
        """Test that error messages format correctly with parameters."""
        # Test location not found message
        message = ErrorHandler.ERROR_MESSAGES['location_not_found'].format(
            zip_code=self.test_zip_code
        )
        self.assertIn(self.test_zip_code, message)
        
        # Test weather data unavailable message
        message = ErrorHandler.ERROR_MESSAGES['weather_data_unavailable'].format(
            location="Test City, TS"
        )
        self.assertIn("Test City, TS", message)
        
        # Test invalid zip format message
        message = ErrorHandler.ERROR_MESSAGES['invalid_zip_format'].format(
            zip_code="invalid"
        )
        self.assertIn("invalid", message)
        
        # Test configuration error message
        message = ErrorHandler.ERROR_MESSAGES['configuration_error'].format(
            error="Test error"
        )
        self.assertIn("Test error", message)
        
        # Test no data available message
        message = ErrorHandler.ERROR_MESSAGES['no_data_available'].format(
            zip_code=self.test_zip_code
        )
        self.assertIn(self.test_zip_code, message)
        
        # Test unexpected error message
        message = ErrorHandler.ERROR_MESSAGES['unexpected_error'].format(
            error="Test unexpected error"
        )
        self.assertIn("Test unexpected error", message)
    
    def test_exit_codes_are_unique(self):
        """Test that different error types have unique exit codes."""
        test_errors = [
            (NetworkError("test"), 2),
            (ServiceUnavailableError("test"), 3),
            (RateLimitError("test"), 4),
            (LocationNotFoundError("test"), 5),
            (WeatherDataNotFoundError("test"), 6),
            (ConfigurationError("test"), 7),
            (ValueError("invalid zip code"), 1),
            (RuntimeError("unexpected"), 8)
        ]
        
        exit_codes = []
        for error, expected_code in test_errors:
            _, actual_code = ErrorHandler.handle_error(error, self.test_zip_code)
            self.assertEqual(actual_code, expected_code)
            exit_codes.append(actual_code)
        
        # Ensure all exit codes are unique
        self.assertEqual(len(exit_codes), len(set(exit_codes)))


if __name__ == '__main__':
    unittest.main()