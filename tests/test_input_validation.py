"""Unit tests for input validation utilities."""

import unittest
import sys
from io import StringIO
from unittest.mock import patch
import argparse

from weather_cli.utils.input_validation import (
    ZipCodeValidator,
    WeatherArgumentParser,
    validate_zip_code_input
)


class TestZipCodeValidator(unittest.TestCase):
    """Test cases for ZipCodeValidator class."""
    
    def test_valid_5_digit_zip_codes(self):
        """Test validation of valid 5-digit zip codes."""
        valid_zips = ['12345', '00000', '99999', '01234', '90210']
        
        for zip_code in valid_zips:
            with self.subTest(zip_code=zip_code):
                self.assertTrue(ZipCodeValidator.is_valid_zip_code(zip_code))
    
    def test_valid_5_plus_4_zip_codes(self):
        """Test validation of valid 5+4 zip codes."""
        valid_zips = ['12345-6789', '00000-0000', '99999-9999', '01234-5678']
        
        for zip_code in valid_zips:
            with self.subTest(zip_code=zip_code):
                self.assertTrue(ZipCodeValidator.is_valid_zip_code(zip_code))
    
    def test_invalid_zip_codes(self):
        """Test validation of invalid zip codes."""
        invalid_zips = [
            '1234',      # Too short
            '123456',    # Too long (6 digits)
            '12345-678', # Invalid +4 format (3 digits)
            '12345-67890', # Invalid +4 format (5 digits)
            'abcde',     # Letters
            '12a45',     # Mixed letters and numbers
            '12345-abcd', # Letters in +4
            '12345 6789', # Space instead of dash
            '12345_6789', # Underscore instead of dash
            '',          # Empty string
            '   ',       # Whitespace only
            '12345-',    # Missing +4 digits
            '-6789',     # Missing 5-digit part
            '12-345-6789', # Too many dashes
        ]
        
        for zip_code in invalid_zips:
            with self.subTest(zip_code=zip_code):
                self.assertFalse(ZipCodeValidator.is_valid_zip_code(zip_code))
    
    def test_none_and_non_string_inputs(self):
        """Test validation with None and non-string inputs."""
        invalid_inputs = [None, 123, 12345, [], {}, True, False]
        
        for invalid_input in invalid_inputs:
            with self.subTest(input=invalid_input):
                self.assertFalse(ZipCodeValidator.is_valid_zip_code(invalid_input))
    
    def test_zip_code_with_whitespace(self):
        """Test validation of zip codes with surrounding whitespace."""
        test_cases = [
            (' 12345 ', True),
            ('  12345-6789  ', True),
            ('\t12345\n', True),
            (' 1234 ', False),  # Still invalid even with whitespace
            ('  abcde  ', False),
        ]
        
        for zip_code, expected in test_cases:
            with self.subTest(zip_code=repr(zip_code)):
                self.assertEqual(ZipCodeValidator.is_valid_zip_code(zip_code), expected)
    
    def test_normalize_zip_code(self):
        """Test zip code normalization."""
        test_cases = [
            ('12345', '12345'),
            (' 12345 ', '12345'),
            ('  12345-6789  ', '12345-6789'),
            ('\t12345\n', '12345'),
            ('', ''),
            ('   ', ''),
            (None, ''),
        ]
        
        for input_zip, expected in test_cases:
            with self.subTest(input=repr(input_zip)):
                result = ZipCodeValidator.normalize_zip_code(input_zip)
                self.assertEqual(result, expected)


class TestWeatherArgumentParser(unittest.TestCase):
    """Test cases for WeatherArgumentParser class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.parser = WeatherArgumentParser()
    
    def test_no_arguments(self):
        """Test parsing with no arguments."""
        args = self.parser.parse_args([])
        self.assertIsNone(args.zip_code)
        self.assertFalse(args.config)
    
    def test_valid_5_digit_zip_code(self):
        """Test parsing with valid 5-digit zip code."""
        args = self.parser.parse_args(['12345'])
        self.assertEqual(args.zip_code, '12345')
        self.assertFalse(args.config)
    
    def test_valid_5_plus_4_zip_code(self):
        """Test parsing with valid 5+4 zip code."""
        args = self.parser.parse_args(['12345-6789'])
        self.assertEqual(args.zip_code, '12345-6789')
        self.assertFalse(args.config)
    
    def test_zip_code_with_whitespace(self):
        """Test parsing zip code with whitespace."""
        args = self.parser.parse_args([' 12345 '])
        self.assertEqual(args.zip_code, '12345')
    
    def test_config_flag(self):
        """Test parsing with config flag."""
        args = self.parser.parse_args(['--config'])
        self.assertIsNone(args.zip_code)
        self.assertTrue(args.config)
    
    def test_invalid_zip_code_exits(self):
        """Test that invalid zip code causes system exit."""
        invalid_zips = ['1234', 'abcde', '12345-abc', '123456']
        
        for invalid_zip in invalid_zips:
            with self.subTest(zip_code=invalid_zip):
                with self.assertRaises(SystemExit) as cm:
                    with patch('sys.stderr', new_callable=StringIO):
                        self.parser.parse_args([invalid_zip])
                self.assertEqual(cm.exception.code, 1)
    
    @patch('sys.stderr', new_callable=StringIO)
    def test_invalid_zip_code_error_message(self, mock_stderr):
        """Test error message for invalid zip code."""
        with self.assertRaises(SystemExit):
            self.parser.parse_args(['invalid'])
        
        error_output = mock_stderr.getvalue()
        self.assertIn("Invalid zip code format 'invalid'", error_output)
        self.assertIn("Valid zip code formats:", error_output)
        self.assertIn("5-digit: 12345", error_output)
        self.assertIn("5+4 digit: 12345-6789", error_output)
    
    def test_help_message(self):
        """Test help message content."""
        with self.assertRaises(SystemExit) as cm:
            with patch('sys.stdout', new_callable=StringIO) as mock_stdout:
                self.parser.parse_args(['--help'])
        
        self.assertEqual(cm.exception.code, 0)
        help_output = mock_stdout.getvalue()
        
        # Check for key help content
        self.assertIn('Get current weather conditions', help_output)
        self.assertIn('Examples:', help_output)
        self.assertIn('weather 12345', help_output)
        self.assertIn('Supported zip code formats:', help_output)
    
    def test_version_flag(self):
        """Test version flag."""
        with self.assertRaises(SystemExit) as cm:
            with patch('sys.stdout', new_callable=StringIO) as mock_stdout:
                self.parser.parse_args(['--version'])
        
        self.assertEqual(cm.exception.code, 0)
        version_output = mock_stdout.getvalue()
        self.assertIn('1.0.0', version_output)


class TestValidateZipCodeInput(unittest.TestCase):
    """Test cases for validate_zip_code_input function."""
    
    def test_valid_zip_codes(self):
        """Test validation of valid zip codes."""
        valid_zips = ['12345', '12345-6789', ' 12345 ', '  12345-6789  ']
        expected = ['12345', '12345-6789', '12345', '12345-6789']
        
        for zip_code, expected_result in zip(valid_zips, expected):
            with self.subTest(zip_code=zip_code):
                result = validate_zip_code_input(zip_code)
                self.assertEqual(result, expected_result)
    
    def test_invalid_zip_codes_raise_error(self):
        """Test that invalid zip codes raise ValueError."""
        invalid_zips = ['1234', 'abcde', '12345-abc', '', '   ']
        
        for zip_code in invalid_zips:
            with self.subTest(zip_code=zip_code):
                with self.assertRaises(ValueError) as cm:
                    validate_zip_code_input(zip_code)
                self.assertIn('Invalid zip code format', str(cm.exception))


if __name__ == '__main__':
    unittest.main()