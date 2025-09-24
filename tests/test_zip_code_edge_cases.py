"""Tests for different zip code formats and edge cases."""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
from io import StringIO

from weather_cli.utils.input_validation import (
    ZipCodeValidator, 
    WeatherArgumentParser, 
    validate_zip_code_input
)
from weather_cli.services.location_service import LocationService, LocationNotFoundError
from weather_cli.models.data_models import Location
import weather


class TestZipCodeFormatValidation(unittest.TestCase):
    """Test validation of various zip code formats."""
    
    def test_standard_5_digit_zip_codes(self):
        """Test standard 5-digit zip codes."""
        valid_5_digit_zips = [
            '00000',  # Minimum value
            '12345',  # Common format
            '90210',  # Famous zip code
            '99999',  # Maximum value
            '01234',  # Leading zero
            '10001',  # NYC zip code
            '60601',  # Chicago zip code
            '90028',  # Hollywood zip code
            '33101',  # Miami zip code
            '02101'   # Boston zip code
        ]
        
        for zip_code in valid_5_digit_zips:
            with self.subTest(zip_code=zip_code):
                self.assertTrue(ZipCodeValidator.is_valid_zip_code(zip_code))
                # Test that validation function also works
                result = validate_zip_code_input(zip_code)
                self.assertEqual(result, zip_code)
    
    def test_extended_5_plus_4_zip_codes(self):
        """Test 5+4 format zip codes."""
        valid_extended_zips = [
            '12345-6789',  # Standard format
            '00000-0000',  # Minimum values
            '99999-9999',  # Maximum values
            '01234-5678',  # Leading zeros
            '90210-1234',  # Famous zip with extension
            '10001-0001',  # NYC with extension
            '60601-2345',  # Chicago with extension
        ]
        
        for zip_code in valid_extended_zips:
            with self.subTest(zip_code=zip_code):
                self.assertTrue(ZipCodeValidator.is_valid_zip_code(zip_code))
                result = validate_zip_code_input(zip_code)
                self.assertEqual(result, zip_code)
    
    def test_zip_codes_with_whitespace(self):
        """Test zip codes with various whitespace patterns."""
        whitespace_test_cases = [
            (' 12345', '12345'),           # Leading space
            ('12345 ', '12345'),           # Trailing space
            (' 12345 ', '12345'),          # Both spaces
            ('  12345  ', '12345'),        # Multiple spaces
            ('\t12345\t', '12345'),        # Tabs
            ('\n12345\n', '12345'),        # Newlines
            (' 12345-6789 ', '12345-6789'), # Extended with spaces
            ('\t12345-6789\n', '12345-6789'), # Extended with mixed whitespace
        ]
        
        for input_zip, expected_zip in whitespace_test_cases:
            with self.subTest(input=repr(input_zip)):
                self.assertTrue(ZipCodeValidator.is_valid_zip_code(input_zip))
                result = validate_zip_code_input(input_zip)
                self.assertEqual(result, expected_zip)
    
    def test_invalid_zip_code_formats(self):
        """Test various invalid zip code formats."""
        invalid_zip_codes = [
            # Too short
            '',
            '1',
            '12',
            '123',
            '1234',
            
            # Too long (5-digit part)
            '123456',
            '1234567',
            
            # Invalid 5+4 formats
            '12345-',          # Missing +4 part
            '12345-1',         # +4 part too short
            '12345-12',        # +4 part too short
            '12345-123',       # +4 part too short
            '12345-12345',     # +4 part too long
            
            # Invalid characters
            'abcde',           # All letters
            '12a45',           # Mixed letters and numbers
            '12345-abcd',      # Letters in +4 part
            '1234a-5678',      # Letter in 5-digit part
            
            # Invalid separators
            '12345 6789',      # Space instead of dash
            '12345_6789',      # Underscore instead of dash
            '12345.6789',      # Period instead of dash
            '12345/6789',      # Slash instead of dash
            '12345+6789',      # Plus instead of dash
            
            # Multiple separators
            '12-345-6789',     # Too many dashes
            '12345--6789',     # Double dash
            
            # Special characters
            '12345!',          # Exclamation mark
            '12345@6789',      # At symbol
            '12345#6789',      # Hash symbol
            '12345$6789',      # Dollar sign
            '12345%6789',      # Percent sign
            
            # Only whitespace
            '   ',
            '\t\t\t',
            '\n\n\n',
            
            # Mixed invalid patterns
            ' 1234 ',          # Short with whitespace
            ' abcde ',         # Letters with whitespace
            ' 12345-abc ',     # Invalid +4 with whitespace
        ]
        
        for invalid_zip in invalid_zip_codes:
            with self.subTest(zip_code=repr(invalid_zip)):
                self.assertFalse(ZipCodeValidator.is_valid_zip_code(invalid_zip))
                with self.assertRaises(ValueError):
                    validate_zip_code_input(invalid_zip)
    
    def test_non_string_inputs(self):
        """Test non-string inputs to zip code validation."""
        non_string_inputs = [
            None,
            123,
            12345,
            12345.0,
            [],
            {},
            set(),
            True,
            False,
            object(),
        ]
        
        for invalid_input in non_string_inputs:
            with self.subTest(input=type(invalid_input).__name__):
                self.assertFalse(ZipCodeValidator.is_valid_zip_code(invalid_input))
                with self.assertRaises((ValueError, TypeError)):
                    validate_zip_code_input(invalid_input)


class TestZipCodeNormalization(unittest.TestCase):
    """Test zip code normalization functionality."""
    
    def test_normalize_valid_zip_codes(self):
        """Test normalization of valid zip codes."""
        normalization_cases = [
            ('12345', '12345'),
            (' 12345', '12345'),
            ('12345 ', '12345'),
            (' 12345 ', '12345'),
            ('  12345  ', '12345'),
            ('\t12345\t', '12345'),
            ('\n12345\n', '12345'),
            ('12345-6789', '12345-6789'),
            (' 12345-6789 ', '12345-6789'),
            ('\t12345-6789\n', '12345-6789'),
        ]
        
        for input_zip, expected in normalization_cases:
            with self.subTest(input=repr(input_zip)):
                result = ZipCodeValidator.normalize_zip_code(input_zip)
                self.assertEqual(result, expected)
    
    def test_normalize_invalid_inputs(self):
        """Test normalization of invalid inputs."""
        invalid_inputs = [
            (None, ''),
            ('', ''),
            ('   ', ''),
            ('\t\t\t', ''),
            ('\n\n\n', ''),
        ]
        
        for input_zip, expected in invalid_inputs:
            with self.subTest(input=repr(input_zip)):
                result = ZipCodeValidator.normalize_zip_code(input_zip)
                self.assertEqual(result, expected)


class TestCommandLineArgumentParsing(unittest.TestCase):
    """Test command-line argument parsing with various zip code formats."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.parser = WeatherArgumentParser()
    
    def test_valid_zip_code_arguments(self):
        """Test parsing valid zip code arguments."""
        valid_test_cases = [
            ('12345', '12345'),
            ('12345-6789', '12345-6789'),
            (' 12345 ', '12345'),  # Should be normalized
            (' 12345-6789 ', '12345-6789'),  # Should be normalized
        ]
        
        for input_arg, expected_zip in valid_test_cases:
            with self.subTest(input=repr(input_arg)):
                args = self.parser.parse_args([input_arg])
                self.assertEqual(args.zip_code, expected_zip)
                self.assertFalse(args.config)
    
    def test_invalid_zip_code_arguments_exit(self):
        """Test that invalid zip code arguments cause system exit."""
        invalid_args = [
            '1234',      # Too short
            'abcde',     # Letters
            '12345-abc', # Invalid +4
            '123456',    # Too long
        ]
        
        for invalid_arg in invalid_args:
            with self.subTest(arg=repr(invalid_arg)):
                with self.assertRaises(SystemExit) as cm:
                    with patch('sys.stderr', new_callable=StringIO):
                        self.parser.parse_args([invalid_arg])
                self.assertEqual(cm.exception.code, 1)
    
    @patch('sys.stderr', new_callable=StringIO)
    def test_invalid_zip_code_error_messages(self, mock_stderr):
        """Test error messages for invalid zip codes."""
        test_cases = [
            ('1234', 'Invalid zip code format \'1234\''),
            ('abcde', 'Invalid zip code format \'abcde\''),
            ('12345-abc', 'Invalid zip code format \'12345-abc\''),
        ]
        
        for invalid_zip, expected_message in test_cases:
            with self.subTest(zip_code=invalid_zip):
                with self.assertRaises(SystemExit):
                    self.parser.parse_args([invalid_zip])
                
                error_output = mock_stderr.getvalue()
                self.assertIn(expected_message, error_output)
                self.assertIn("Valid zip code formats:", error_output)
                self.assertIn("5-digit: 12345", error_output)
                self.assertIn("5+4 digit: 12345-6789", error_output)
                
                # Clear stderr for next test
                mock_stderr.truncate(0)
                mock_stderr.seek(0)


class TestLocationServiceZipCodeEdgeCases(unittest.TestCase):
    """Test location service with various zip code edge cases."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_api_client = Mock()
        self.location_service = LocationService(api_client=self.mock_api_client)
    
    def test_resolve_leading_zero_zip_codes(self):
        """Test resolving zip codes with leading zeros."""
        leading_zero_zips = ['01234', '00501', '02101', '03101']
        
        for zip_code in leading_zero_zips:
            with self.subTest(zip_code=zip_code):
                # Mock successful geocoding response
                geocoding_response = {
                    'result': {
                        'addressMatches': [
                            {
                                'coordinates': {'x': -71.0589, 'y': 42.3601},
                                'addressComponents': {
                                    'city': 'Boston',
                                    'state': 'MA'
                                }
                            }
                        ]
                    }
                }
                
                self.mock_api_client.get.return_value = geocoding_response
                
                result = self.location_service.resolve_zip_code(zip_code)
                
                self.assertEqual(result.zip_code, zip_code)
                self.assertEqual(result.city, 'Boston')
                self.assertEqual(result.state, 'MA')
    
    def test_resolve_extended_zip_codes(self):
        """Test resolving extended 5+4 zip codes."""
        extended_zips = ['12345-6789', '90210-1234', '10001-0001']
        
        for zip_code in extended_zips:
            with self.subTest(zip_code=zip_code):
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
                
                result = self.location_service.resolve_zip_code(zip_code)
                
                self.assertEqual(result.zip_code, zip_code)
                self.assertEqual(result.city, 'New York')
                self.assertEqual(result.state, 'NY')
    
    def test_resolve_nonexistent_zip_codes(self):
        """Test resolving zip codes that don't exist."""
        nonexistent_zips = ['00000', '99999', '11111']
        
        for zip_code in nonexistent_zips:
            with self.subTest(zip_code=zip_code):
                # Mock no matches response
                geocoding_response = {
                    'result': {
                        'addressMatches': []
                    }
                }
                
                self.mock_api_client.get.return_value = geocoding_response
                
                with self.assertRaises(LocationNotFoundError) as context:
                    self.location_service.resolve_zip_code(zip_code)
                
                self.assertIn(f"No location found for zip code {zip_code}", str(context.exception))
    
    def test_resolve_zip_codes_with_partial_data(self):
        """Test resolving zip codes that return partial location data."""
        test_cases = [
            # Missing state
            {
                'zip_code': '12345',
                'response': {
                    'result': {
                        'addressMatches': [
                            {
                                'coordinates': {'x': -74.0060, 'y': 40.7128},
                                'addressComponents': {
                                    'city': 'New York'
                                    # Missing 'state'
                                }
                            }
                        ]
                    }
                },
                'expected_state': 'Unknown'
            },
            # Missing city
            {
                'zip_code': '54321',
                'response': {
                    'result': {
                        'addressMatches': [
                            {
                                'coordinates': {'x': -74.0060, 'y': 40.7128},
                                'addressComponents': {
                                    'state': 'NY'
                                    # Missing 'city'
                                }
                            }
                        ]
                    }
                },
                'expected_city': 'Unknown'
            }
        ]
        
        for test_case in test_cases:
            with self.subTest(zip_code=test_case['zip_code']):
                self.mock_api_client.get.return_value = test_case['response']
                
                result = self.location_service.resolve_zip_code(test_case['zip_code'])
                
                self.assertEqual(result.zip_code, test_case['zip_code'])
                if 'expected_state' in test_case:
                    self.assertEqual(result.state, test_case['expected_state'])
                if 'expected_city' in test_case:
                    self.assertEqual(result.city, test_case['expected_city'])


class TestMainScriptZipCodeHandling(unittest.TestCase):
    """Test main script handling of various zip code scenarios."""
    
    @patch('weather.LocationService')
    @patch('weather.WeatherService')
    @patch('weather.AlertService')
    @patch('weather.NetworkConnectivityChecker.is_connected')
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stdout', new_callable=StringIO)
    def test_main_with_various_valid_zip_formats(self, mock_stdout, mock_parser, 
                                                mock_get_zip, mock_is_connected,
                                                mock_alert_service, mock_weather_service, 
                                                mock_location_service):
        """Test main script with various valid zip code formats."""
        valid_zip_codes = ['12345', '12345-6789', '01234', '90210-1234']
        
        for zip_code in valid_zip_codes:
            with self.subTest(zip_code=zip_code):
                # Reset mocks
                mock_stdout.truncate(0)
                mock_stdout.seek(0)
                
                # Setup mocks
                mock_is_connected.return_value = True
                mock_get_zip.return_value = zip_code
                
                mock_args = Mock()
                mock_args.config = False
                mock_args.zip_code = zip_code
                mock_parser.return_value.parse_args.return_value = mock_args
                
                # Mock successful services
                test_location = Location(
                    zip_code=zip_code,
                    latitude=40.7128,
                    longitude=-74.0060,
                    city="Test City",
                    state="TS"
                )
                
                from weather_cli.models.data_models import WeatherData
                test_weather = WeatherData(
                    temperature_f=72.0,
                    temperature_c=22.2,
                    precipitation_probability=15,
                    conditions="Clear",
                    location="Test City, TS"
                )
                
                mock_location_service.return_value.resolve_zip_code.return_value = test_location
                mock_weather_service.return_value.get_current_weather.return_value = test_weather
                mock_alert_service.return_value.get_active_advisories.return_value = []
                
                # Run main function
                weather.main()
                
                # Verify output contains weather data
                output = mock_stdout.getvalue()
                self.assertIn("72°F", output)
                self.assertIn("Test City, TS", output)
    
    @patch('weather.get_zip_code')
    @patch('weather.WeatherArgumentParser')
    @patch('sys.stderr', new_callable=StringIO)
    @patch('sys.exit')
    def test_main_with_no_zip_code(self, mock_exit, mock_stderr, mock_parser, mock_get_zip):
        """Test main script when no zip code is provided or configured."""
        # Setup mocks
        mock_get_zip.return_value = None  # No zip code available
        
        mock_args = Mock()
        mock_args.config = False
        mock_args.zip_code = None
        mock_parser.return_value.parse_args.return_value = mock_args
        
        # Run main function
        weather.main()
        
        # Verify error handling - should exit with code 1 for missing zip code
        mock_exit.assert_called_with(1)
        stderr_output = mock_stderr.getvalue()
        self.assertIn("No zip code provided", stderr_output)
        self.assertIn("weather --config", stderr_output)


if __name__ == '__main__':
    unittest.main()