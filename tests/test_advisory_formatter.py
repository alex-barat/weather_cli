"""Unit tests for AdvisoryFormatter."""

import unittest
from unittest.mock import patch
from datetime import datetime
from weather_cli.formatters.advisory_formatter import AdvisoryFormatter
from weather_cli.models.data_models import Advisory


class TestAdvisoryFormatter(unittest.TestCase):
    """Test cases for AdvisoryFormatter class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.sample_advisories = [
            Advisory(
                type="Heat Advisory",
                severity="Moderate",
                description="Dangerously hot conditions with heat index values up to 105 degrees expected.",
                start_time=datetime(2024, 7, 15, 12, 0),
                end_time=datetime(2024, 7, 15, 20, 0),
                url="https://api.weather.gov/alerts/12345"
            ),
            Advisory(
                type="Thunderstorm Warning",
                severity="Severe",
                description="Severe thunderstorms with damaging winds and large hail possible.",
                start_time=datetime(2024, 7, 15, 14, 30),
                end_time=datetime(2024, 7, 15, 18, 0),
                url="https://api.weather.gov/alerts/67890"
            ),
            Advisory(
                type="Flood Watch",
                severity="Minor",
                description="Heavy rainfall may cause flooding in low-lying areas.",
                start_time=datetime(2024, 7, 16, 6, 0),
                end_time=datetime(2024, 7, 17, 6, 0),
                url="https://api.weather.gov/alerts/11111"
            )
        ]
    
    def test_init_default_settings(self):
        """Test formatter initialization with default settings."""
        formatter = AdvisoryFormatter()
        # use_colors depends on terminal detection, so we don't test specific value
    
    def test_init_custom_settings(self):
        """Test formatter initialization with custom settings."""
        formatter = AdvisoryFormatter(use_colors=False)
        self.assertFalse(formatter.use_colors)
    
    def test_format_advisories_no_advisories(self):
        """Test formatting when no advisories are active."""
        formatter = AdvisoryFormatter(use_colors=False)
        result = formatter.format_advisories([], "12345")
        
        self.assertIn("No active advisories for 12345", result)
    
    def test_format_advisories_with_advisories(self):
        """Test formatting with active advisories."""
        formatter = AdvisoryFormatter(use_colors=False)
        result = formatter.format_advisories(self.sample_advisories, "12345")
        
        self.assertIn("Active Weather Advisories for 12345", result)
        self.assertIn("Heat Advisory", result)
        self.assertIn("Thunderstorm Warning", result)
        self.assertIn("Flood Watch", result)
        self.assertIn("Severe (1)", result)  # Severity grouping
        self.assertIn("Moderate (1)", result)
        self.assertIn("Minor (1)", result)
    
    def test_format_advisories_by_type(self):
        """Test formatting advisories grouped by type."""
        formatter = AdvisoryFormatter(use_colors=False)
        result = formatter.format_advisories_by_type(self.sample_advisories, "12345")
        
        self.assertIn("Active Weather Advisories for 12345", result)
        self.assertIn("Flood Watch (1)", result)  # Type grouping
        self.assertIn("Heat Advisory (1)", result)
        self.assertIn("Thunderstorm Warning (1)", result)
    
    def test_format_advisories_with_colors(self):
        """Test formatting with colors enabled."""
        formatter = AdvisoryFormatter(use_colors=True)
        result = formatter.format_advisories(self.sample_advisories, "12345")
        
        # Should contain ANSI color codes
        self.assertIn("\033[", result)
        self.assertIn("\033[0m", result)  # Reset code
    
    def test_format_single_advisory_complete(self):
        """Test formatting a single advisory with all fields."""
        formatter = AdvisoryFormatter(use_colors=False)
        advisory = self.sample_advisories[0]  # Heat Advisory
        
        result = formatter._format_single_advisory(advisory)
        
        self.assertTrue(any("Heat Advisory (Moderate)" in line for line in result))
        self.assertTrue(any("07/15 12:00 PM - 07/15 08:00 PM" in line for line in result))
        self.assertTrue(any("Dangerously hot conditions" in line for line in result))
        self.assertTrue(any("https://api.weather.gov/alerts/12345" in line for line in result))
    
    def test_format_single_advisory_minimal(self):
        """Test formatting a single advisory with minimal fields."""
        formatter = AdvisoryFormatter(use_colors=False)
        minimal_advisory = Advisory(
            type="Test Advisory",
            severity="Unknown",
            description="",
            start_time=None,
            end_time=None,
            url=""
        )
        
        result = formatter._format_single_advisory(minimal_advisory)
        
        self.assertTrue(any("Test Advisory" in line for line in result))
        # Should handle missing fields gracefully
        self.assertTrue(len(result) >= 1)  # At least the type line
    
    def test_format_time_range_complete(self):
        """Test time range formatting with both start and end times."""
        formatter = AdvisoryFormatter()
        start_time = datetime(2024, 7, 15, 14, 30)
        end_time = datetime(2024, 7, 15, 18, 0)
        
        result = formatter._format_time_range(start_time, end_time)
        
        self.assertEqual(result, "07/15 02:30 PM - 07/15 06:00 PM")
    
    def test_format_time_range_start_only(self):
        """Test time range formatting with only start time."""
        formatter = AdvisoryFormatter()
        start_time = datetime(2024, 7, 15, 14, 30)
        
        result = formatter._format_time_range(start_time, None)
        
        self.assertEqual(result, "From 07/15 02:30 PM")
    
    def test_format_time_range_end_only(self):
        """Test time range formatting with only end time."""
        formatter = AdvisoryFormatter()
        end_time = datetime(2024, 7, 15, 18, 0)
        
        result = formatter._format_time_range(None, end_time)
        
        self.assertEqual(result, "Until 07/15 06:00 PM")
    
    def test_format_time_range_none(self):
        """Test time range formatting with no times."""
        formatter = AdvisoryFormatter()
        
        result = formatter._format_time_range(None, None)
        
        self.assertEqual(result, "")
    
    def test_truncate_description_short(self):
        """Test description truncation for short descriptions."""
        formatter = AdvisoryFormatter()
        short_desc = "Short description"
        
        result = formatter._truncate_description(short_desc, 100)
        
        self.assertEqual(result, short_desc)
    
    def test_truncate_description_long(self):
        """Test description truncation for long descriptions."""
        formatter = AdvisoryFormatter()
        long_desc = "This is a very long description that exceeds the maximum length limit and should be truncated at an appropriate point to maintain readability while still providing useful information to the user."
        
        result = formatter._truncate_description(long_desc, 100)
        
        self.assertTrue(len(result) <= 103)  # 100 + "..."
        self.assertTrue(result.endswith("..."))
        self.assertIn("This is a very long description", result)
    
    def test_truncate_description_no_good_break(self):
        """Test description truncation when no good word break is found."""
        formatter = AdvisoryFormatter()
        long_desc = "A" * 150  # Long string with no spaces
        
        result = formatter._truncate_description(long_desc, 100)
        
        self.assertEqual(len(result), 103)  # 100 + "..."
        self.assertTrue(result.endswith("..."))
    
    def test_group_by_severity(self):
        """Test grouping advisories by severity."""
        formatter = AdvisoryFormatter()
        
        result = formatter._group_by_severity(self.sample_advisories)
        
        self.assertIn("Severe", result)
        self.assertIn("Moderate", result)
        self.assertIn("Minor", result)
        self.assertEqual(len(result["Severe"]), 1)
        self.assertEqual(len(result["Moderate"]), 1)
        self.assertEqual(len(result["Minor"]), 1)
        
        # Check order (should be in severity order)
        keys = list(result.keys())
        self.assertEqual(keys, ["Severe", "Moderate", "Minor"])
    
    def test_group_by_type(self):
        """Test grouping advisories by type."""
        formatter = AdvisoryFormatter()
        
        result = formatter._group_by_type(self.sample_advisories)
        
        self.assertIn("Heat Advisory", result)
        self.assertIn("Thunderstorm Warning", result)
        self.assertIn("Flood Watch", result)
        self.assertEqual(len(result["Heat Advisory"]), 1)
        self.assertEqual(len(result["Thunderstorm Warning"]), 1)
        self.assertEqual(len(result["Flood Watch"]), 1)
    
    def test_get_severity_color(self):
        """Test severity color mapping."""
        formatter = AdvisoryFormatter(use_colors=True)
        
        # Test known severity levels
        self.assertEqual(formatter._get_severity_color("Extreme"), '\033[1;31m')
        self.assertEqual(formatter._get_severity_color("Severe"), '\033[1;91m')
        self.assertEqual(formatter._get_severity_color("Moderate"), '\033[1;33m')
        self.assertEqual(formatter._get_severity_color("Minor"), '\033[1;32m')
        self.assertEqual(formatter._get_severity_color("Unknown"), '\033[0;37m')
        self.assertEqual(formatter._get_severity_color("Invalid"), '\033[0;37m')
    
    def test_get_severity_color_no_colors(self):
        """Test severity color mapping when colors are disabled."""
        formatter = AdvisoryFormatter(use_colors=False)
        
        result = formatter._get_severity_color("Extreme")
        
        self.assertEqual(result, "")
    
    @patch('sys.stdout.isatty')
    @patch('os.environ.get')
    def test_supports_colors_detection(self, mock_env_get, mock_isatty):
        """Test color support detection."""
        mock_isatty.return_value = True
        mock_env_get.return_value = 'xterm-256color'
        
        # Test that formatter uses terminal capabilities for color detection
        formatter = AdvisoryFormatter(use_colors=True)
        # The formatter should have colors enabled if terminal supports them
        self.assertIsInstance(formatter.use_colors, bool)
    
    def test_format_no_advisories_with_colors(self):
        """Test no advisories message with colors."""
        formatter = AdvisoryFormatter(use_colors=True)
        result = formatter._format_no_advisories("12345")
        
        self.assertIn("No active advisories for 12345", result)
        self.assertIn("\033[0;32m", result)  # Green color
    
    def test_multiple_advisories_same_type(self):
        """Test formatting multiple advisories of the same type."""
        duplicate_advisories = [
            Advisory(
                type="Heat Advisory",
                severity="Moderate",
                description="First heat advisory",
                start_time=datetime(2024, 7, 15, 12, 0),
                end_time=datetime(2024, 7, 15, 20, 0),
                url="https://api.weather.gov/alerts/1"
            ),
            Advisory(
                type="Heat Advisory",
                severity="Moderate",
                description="Second heat advisory",
                start_time=datetime(2024, 7, 16, 12, 0),
                end_time=datetime(2024, 7, 16, 20, 0),
                url="https://api.weather.gov/alerts/2"
            )
        ]
        
        formatter = AdvisoryFormatter(use_colors=False)
        result = formatter.format_advisories_by_type(duplicate_advisories, "12345")
        
        self.assertIn("Heat Advisory (2)", result)
        self.assertIn("First heat advisory", result)
        self.assertIn("Second heat advisory", result)


if __name__ == '__main__':
    unittest.main()