"""Unit tests for OutputFormatter."""

import unittest
from datetime import datetime
from weather_cli.formatters.output_formatter import OutputFormatter
from weather_cli.models.data_models import WeatherData, Advisory


class TestOutputFormatter(unittest.TestCase):
    """Test cases for OutputFormatter class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.sample_weather_data = WeatherData(
            temperature_f=75.0,
            temperature_c=24.0,
            precipitation_probability=30,
            conditions="Partly Cloudy",
            location="Chicago, IL"
        )
        
        self.sample_advisories = [
            Advisory(
                type="Heat Advisory",
                severity="Moderate",
                description="Hot weather expected with heat index up to 105 degrees.",
                start_time=datetime(2024, 7, 15, 12, 0),
                end_time=datetime(2024, 7, 15, 20, 0),
                url="https://api.weather.gov/alerts/12345"
            ),
            Advisory(
                type="Thunderstorm Warning",
                severity="Severe",
                description="Severe thunderstorms with damaging winds possible.",
                start_time=datetime(2024, 7, 15, 14, 30),
                end_time=datetime(2024, 7, 15, 18, 0),
                url="https://api.weather.gov/alerts/67890"
            )
        ]
    
    def test_init_default_settings(self):
        """Test formatter initialization with default settings."""
        formatter = OutputFormatter()
        self.assertEqual(formatter.weather_formatter.temperature_unit, 'F')
        self.assertEqual(formatter.group_advisories_by, 'severity')
    
    def test_init_custom_settings(self):
        """Test formatter initialization with custom settings."""
        formatter = OutputFormatter(
            use_colors=False,
            temperature_unit='C',
            group_advisories_by='type'
        )
        self.assertFalse(formatter.weather_formatter.use_colors)
        self.assertFalse(formatter.advisory_formatter.use_colors)
        self.assertEqual(formatter.weather_formatter.temperature_unit, 'C')
        self.assertEqual(formatter.group_advisories_by, 'type')
    
    def test_format_complete_weather_report_with_advisories(self):
        """Test formatting complete weather report with advisories."""
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_complete_weather_report(
            self.sample_weather_data,
            self.sample_advisories,
            "60601"
        )
        
        # Should contain weather data
        self.assertIn("Weather for Chicago, IL", result)
        self.assertIn("Temperature: 75°F", result)
        self.assertIn("Chance of rain: 30%", result)
        self.assertIn("Conditions: Partly Cloudy", result)
        
        # Should contain advisories
        self.assertIn("Active Weather Advisories for 60601", result)
        self.assertIn("Heat Advisory", result)
        self.assertIn("Thunderstorm Warning", result)
    
    def test_format_complete_weather_report_no_advisories(self):
        """Test formatting complete weather report with no advisories."""
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_complete_weather_report(
            self.sample_weather_data,
            [],
            "60601"
        )
        
        # Should contain weather data
        self.assertIn("Weather for Chicago, IL", result)
        self.assertIn("Temperature: 75°F", result)
        
        # Should contain no advisories message
        self.assertIn("No active advisories for 60601", result)
    
    def test_format_complete_weather_report_group_by_type(self):
        """Test formatting complete weather report with advisories grouped by type."""
        formatter = OutputFormatter(use_colors=False, group_advisories_by='type')
        result = formatter.format_complete_weather_report(
            self.sample_weather_data,
            self.sample_advisories,
            "60601"
        )
        
        # Should group by type instead of severity
        self.assertIn("Heat Advisory (1)", result)
        self.assertIn("Thunderstorm Warning (1)", result)
    
    def test_format_weather_only(self):
        """Test formatting weather data only."""
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_weather_only(self.sample_weather_data)
        
        self.assertIn("Weather for Chicago, IL", result)
        self.assertIn("Temperature: 75°F", result)
        self.assertIn("Chance of rain: 30%", result)
        self.assertIn("Conditions: Partly Cloudy", result)
        
        # Should not contain advisory information
        self.assertNotIn("Advisory", result)
        self.assertNotIn("60601", result)
    
    def test_format_advisories_only_with_advisories(self):
        """Test formatting advisories only."""
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_advisories_only(self.sample_advisories, "60601")
        
        self.assertIn("Active Weather Advisories for 60601", result)
        self.assertIn("Heat Advisory", result)
        self.assertIn("Thunderstorm Warning", result)
        
        # Should not contain weather data
        self.assertNotIn("Temperature", result)
        self.assertNotIn("Chicago, IL", result)
    
    def test_format_advisories_only_no_advisories(self):
        """Test formatting advisories only with no advisories."""
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_advisories_only([], "60601")
        
        self.assertIn("No active advisories for 60601", result)
    
    def test_format_compact_report_with_advisories(self):
        """Test formatting compact report with advisories."""
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_compact_report(self.sample_weather_data, self.sample_advisories)
        
        expected_weather = "Chicago, IL: 75°F, 30% rain, Partly Cloudy"
        self.assertIn(expected_weather, result)
        self.assertIn("1 severe advisory(ies)", result)  # One severe advisory
    
    def test_format_compact_report_with_minor_advisories(self):
        """Test formatting compact report with only minor advisories."""
        minor_advisories = [
            Advisory(
                type="Flood Watch",
                severity="Minor",
                description="Minor flooding possible.",
                start_time=datetime(2024, 7, 16, 6, 0),
                end_time=datetime(2024, 7, 17, 6, 0),
                url="https://api.weather.gov/alerts/11111"
            )
        ]
        
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_compact_report(self.sample_weather_data, minor_advisories)
        
        expected_weather = "Chicago, IL: 75°F, 30% rain, Partly Cloudy"
        self.assertIn(expected_weather, result)
        self.assertIn("1 advisory(ies)", result)  # No severe advisories
    
    def test_format_compact_report_no_advisories(self):
        """Test formatting compact report with no advisories."""
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_compact_report(self.sample_weather_data, [])
        
        expected = "Chicago, IL: 75°F, 30% rain, Partly Cloudy"
        self.assertEqual(result, expected)
    
    def test_format_error_message_with_zip(self):
        """Test formatting error message with zip code context."""
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_error_message("Network connection failed", "12345")
        
        self.assertEqual(result, "Error for 12345: Network connection failed")
    
    def test_format_error_message_without_zip(self):
        """Test formatting error message without zip code context."""
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_error_message("Invalid input format")
        
        self.assertEqual(result, "Error: Invalid input format")
    
    def test_format_error_message_with_colors(self):
        """Test formatting error message with colors enabled."""
        formatter = OutputFormatter(use_colors=True)
        result = formatter.format_error_message("Test error", "12345")
        
        self.assertIn("Error for 12345: Test error", result)
        self.assertIn("\033[1;31m", result)  # Bold red
        self.assertIn("\033[0m", result)     # Reset
    
    def test_set_temperature_unit(self):
        """Test changing temperature unit."""
        formatter = OutputFormatter(temperature_unit='F')
        self.assertEqual(formatter.weather_formatter.temperature_unit, 'F')
        
        formatter.set_temperature_unit('C')
        self.assertEqual(formatter.weather_formatter.temperature_unit, 'C')
        
        formatter.set_temperature_unit('f')  # Test lowercase
        self.assertEqual(formatter.weather_formatter.temperature_unit, 'F')
    
    def test_set_advisory_grouping(self):
        """Test changing advisory grouping method."""
        formatter = OutputFormatter(group_advisories_by='severity')
        self.assertEqual(formatter.group_advisories_by, 'severity')
        
        formatter.set_advisory_grouping('type')
        self.assertEqual(formatter.group_advisories_by, 'type')
        
        formatter.set_advisory_grouping('invalid')  # Should not change
        self.assertEqual(formatter.group_advisories_by, 'type')
    
    def test_disable_colors(self):
        """Test disabling colors for both formatters."""
        formatter = OutputFormatter(use_colors=True)
        
        # Assume colors are initially enabled (depends on terminal detection)
        formatter.enable_colors()  # Ensure they're enabled first
        self.assertTrue(formatter.weather_formatter.use_colors)
        self.assertTrue(formatter.advisory_formatter.use_colors)
        
        formatter.disable_colors()
        self.assertFalse(formatter.weather_formatter.use_colors)
        self.assertFalse(formatter.advisory_formatter.use_colors)
    
    def test_enable_colors(self):
        """Test enabling colors for both formatters."""
        formatter = OutputFormatter(use_colors=False)
        self.assertFalse(formatter.weather_formatter.use_colors)
        self.assertFalse(formatter.advisory_formatter.use_colors)
        
        formatter.enable_colors()
        self.assertTrue(formatter.weather_formatter.use_colors)
        self.assertTrue(formatter.advisory_formatter.use_colors)
    
    def test_format_complete_report_celsius(self):
        """Test formatting complete report in Celsius."""
        formatter = OutputFormatter(use_colors=False, temperature_unit='C')
        result = formatter.format_complete_weather_report(
            self.sample_weather_data,
            [],
            "60601"
        )
        
        self.assertIn("Temperature: 24°C", result)
        self.assertNotIn("°F", result)
    
    def test_compact_report_multiple_severe_advisories(self):
        """Test compact report with multiple severe advisories."""
        severe_advisories = [
            Advisory(
                type="Tornado Warning",
                severity="Extreme",
                description="Tornado warning in effect.",
                start_time=datetime(2024, 7, 15, 15, 0),
                end_time=datetime(2024, 7, 15, 16, 0),
                url="https://api.weather.gov/alerts/1"
            ),
            Advisory(
                type="Severe Thunderstorm Warning",
                severity="Severe",
                description="Severe thunderstorm warning.",
                start_time=datetime(2024, 7, 15, 14, 0),
                end_time=datetime(2024, 7, 15, 17, 0),
                url="https://api.weather.gov/alerts/2"
            ),
            Advisory(
                type="Flood Watch",
                severity="Minor",
                description="Flood watch in effect.",
                start_time=datetime(2024, 7, 16, 6, 0),
                end_time=datetime(2024, 7, 17, 6, 0),
                url="https://api.weather.gov/alerts/3"
            )
        ]
        
        formatter = OutputFormatter(use_colors=False)
        result = formatter.format_compact_report(self.sample_weather_data, severe_advisories)
        
        expected_weather = "Chicago, IL: 75°F, 30% rain, Partly Cloudy"
        self.assertIn(expected_weather, result)
        self.assertIn("2 severe advisory(ies)", result)  # Two severe/extreme advisories


if __name__ == '__main__':
    unittest.main()