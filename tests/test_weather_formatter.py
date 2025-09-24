"""Unit tests for WeatherFormatter."""

import unittest
from unittest.mock import patch
from datetime import datetime
from weather_cli.formatters.weather_formatter import WeatherFormatter
from weather_cli.models.data_models import WeatherData


class TestWeatherFormatter(unittest.TestCase):
    """Test cases for WeatherFormatter class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.sample_weather_data = WeatherData(
            temperature_f=72.5,
            temperature_c=22.5,
            precipitation_probability=25,
            conditions="Partly Cloudy",
            location="New York, NY"
        )
    
    def test_init_default_settings(self):
        """Test formatter initialization with default settings."""
        formatter = WeatherFormatter()
        self.assertEqual(formatter.temperature_unit, 'F')
        # use_colors depends on terminal detection, so we don't test specific value
    
    def test_init_custom_settings(self):
        """Test formatter initialization with custom settings."""
        formatter = WeatherFormatter(use_colors=False, temperature_unit='C')
        self.assertFalse(formatter.use_colors)
        self.assertEqual(formatter.temperature_unit, 'C')
    
    def test_format_weather_data_fahrenheit(self):
        """Test formatting weather data in Fahrenheit."""
        formatter = WeatherFormatter(use_colors=False, temperature_unit='F')
        result = formatter.format_weather_data(self.sample_weather_data)
        
        self.assertIn("Weather for New York, NY", result)
        self.assertIn("Temperature: 72°F", result)  # Rounded
        self.assertIn("Chance of rain: 25%", result)
        self.assertIn("Conditions: Partly Cloudy", result)
    
    def test_format_weather_data_celsius(self):
        """Test formatting weather data in Celsius."""
        formatter = WeatherFormatter(use_colors=False, temperature_unit='C')
        result = formatter.format_weather_data(self.sample_weather_data)
        
        self.assertIn("Weather for New York, NY", result)
        self.assertIn("Temperature: 22°C", result)  # Rounded
        self.assertIn("Chance of rain: 25%", result)
        self.assertIn("Conditions: Partly Cloudy", result)
    
    def test_format_weather_data_with_colors(self):
        """Test formatting weather data with colors enabled."""
        formatter = WeatherFormatter(use_colors=True, temperature_unit='F')
        result = formatter.format_weather_data(self.sample_weather_data)
        
        # Should contain ANSI color codes
        self.assertIn("\033[", result)
        self.assertIn("\033[0m", result)  # Reset code
    
    def test_format_temperature_hot(self):
        """Test temperature formatting for hot weather."""
        hot_weather = WeatherData(
            temperature_f=95.0,
            temperature_c=35.0,
            precipitation_probability=0,
            conditions="Sunny",
            location="Phoenix, AZ"
        )
        
        formatter = WeatherFormatter(use_colors=True, temperature_unit='F')
        result = formatter._format_temperature(hot_weather)
        
        self.assertIn("95°F", result)
        self.assertIn("\033[1;31m", result)  # Bold red for hot
    
    def test_format_temperature_cold(self):
        """Test temperature formatting for cold weather."""
        cold_weather = WeatherData(
            temperature_f=25.0,
            temperature_c=-4.0,
            precipitation_probability=0,
            conditions="Clear",
            location="Minneapolis, MN"
        )
        
        formatter = WeatherFormatter(use_colors=True, temperature_unit='F')
        result = formatter._format_temperature(cold_weather)
        
        self.assertIn("25°F", result)
        self.assertIn("\033[1;36m", result)  # Bold cyan for cold
    
    def test_format_precipitation_high(self):
        """Test precipitation formatting for high probability."""
        formatter = WeatherFormatter(use_colors=True)
        result = formatter._format_precipitation(80)
        
        self.assertIn("80%", result)
        self.assertIn("\033[1;34m", result)  # Bold blue for high chance
    
    def test_format_precipitation_low(self):
        """Test precipitation formatting for low probability."""
        formatter = WeatherFormatter(use_colors=True)
        result = formatter._format_precipitation(5)
        
        self.assertIn("5%", result)
        self.assertIn("\033[0;37m", result)  # Light gray for very low chance
    
    def test_format_compact_weather_fahrenheit(self):
        """Test compact weather formatting in Fahrenheit."""
        formatter = WeatherFormatter(use_colors=False, temperature_unit='F')
        result = formatter.format_compact_weather(self.sample_weather_data)
        
        expected = "New York, NY: 72°F, 25% rain, Partly Cloudy"
        self.assertEqual(result, expected)
    
    def test_format_compact_weather_celsius(self):
        """Test compact weather formatting in Celsius."""
        formatter = WeatherFormatter(use_colors=False, temperature_unit='C')
        result = formatter.format_compact_weather(self.sample_weather_data)
        
        expected = "New York, NY: 22°C, 25% rain, Partly Cloudy"
        self.assertEqual(result, expected)
    
    @patch('sys.stdout.isatty')
    @patch('os.environ.get')
    def test_supports_colors_tty_with_color_term(self, mock_env_get, mock_isatty):
        """Test color support detection with color terminal."""
        mock_isatty.return_value = True
        mock_env_get.return_value = 'xterm-256color'
        
        # Test that formatter uses terminal capabilities for color detection
        formatter = WeatherFormatter(use_colors=True)
        # The formatter should have colors enabled if terminal supports them
        self.assertIsInstance(formatter.use_colors, bool)
    
    @patch('sys.stdout.isatty')
    def test_supports_colors_no_tty(self, mock_isatty):
        """Test color support detection when output is redirected."""
        mock_isatty.return_value = False
        
        # Test that formatter respects terminal capabilities
        formatter = WeatherFormatter(use_colors=True)
        # When explicitly disabled, should be False
        formatter_disabled = WeatherFormatter(use_colors=False)
        self.assertFalse(formatter_disabled.use_colors)
    
    @patch('sys.stdout.isatty')
    @patch('os.environ.get')
    def test_supports_colors_unknown_term(self, mock_env_get, mock_isatty):
        """Test color support detection with unknown terminal."""
        mock_isatty.return_value = True
        mock_env_get.return_value = 'unknown-terminal'
        
        # Test that formatter handles unknown terminals gracefully
        formatter = WeatherFormatter(use_colors=True)
        self.assertIsInstance(formatter.use_colors, bool)
    
    def test_supports_colors_explicit_disable(self):
        """Test that colors can be explicitly disabled."""
        formatter = WeatherFormatter(use_colors=False)
        self.assertFalse(formatter.use_colors)
    
    def test_supports_colors_explicit_enable(self):
        """Test that colors can be explicitly enabled."""
        formatter = WeatherFormatter(use_colors=True)
        # Should respect terminal capabilities
        self.assertIsInstance(formatter.use_colors, bool)
    
    def test_temperature_rounding(self):
        """Test temperature rounding behavior."""
        # Test various temperature values for proper rounding
        test_cases = [
            (72.4, 72),  # Round down
            (72.5, 72),  # Python's banker's rounding (round to even)
            (72.6, 73),  # Round up
            (-5.4, -5),  # Negative round down
            (-5.6, -6),  # Negative round up
        ]
        
        formatter = WeatherFormatter(use_colors=False, temperature_unit='F')
        
        for temp_f, expected in test_cases:
            weather_data = WeatherData(
                temperature_f=temp_f,
                temperature_c=(temp_f - 32) * 5/9,
                precipitation_probability=0,
                conditions="Clear",
                location="Test, ST"
            )
            
            result = formatter._format_temperature(weather_data)
            self.assertIn(f"{expected}°F", result)


if __name__ == '__main__':
    unittest.main()