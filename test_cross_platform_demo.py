#!/usr/bin/env python3
"""Demo script to test cross-platform compatibility features."""

from weather_cli.utils.terminal_utils import terminal_capabilities, CrossPlatformPaths, PlatformInfo
from weather_cli.formatters.weather_formatter import WeatherFormatter
from weather_cli.formatters.advisory_formatter import AdvisoryFormatter
from weather_cli.models.data_models import WeatherData, Advisory
from datetime import datetime

def test_terminal_capabilities():
    """Test terminal capabilities."""
    print("=== Terminal Capabilities Test ===")
    print(f"Platform: {PlatformInfo.get_platform_name()}")
    print(f"Encoding: {terminal_capabilities.encoding}")
    print(f"Color Support: {terminal_capabilities.supports_colors}")
    print(f"Unicode Support: {terminal_capabilities.supports_unicode}")
    print(f"Terminal Size: {terminal_capabilities.terminal_size}")
    print()

def test_unicode_characters():
    """Test Unicode character handling."""
    print("=== Unicode Character Test ===")
    chars = terminal_capabilities.get_safe_unicode_chars()
    
    test_strings = [
        f"Temperature: 72{chars['degree']}F",
        f"Status: {chars['checkmark']} Good",
        f"Warning: {chars['warning']} Alert",
        f"Direction: {chars['arrow_right']} East"
    ]
    
    for test_string in test_strings:
        safe_string = terminal_capabilities.safe_encode(test_string)
        print(f"Original: {test_string}")
        print(f"Safe:     {safe_string}")
    print()

def test_path_operations():
    """Test cross-platform path operations."""
    print("=== Path Operations Test ===")
    config_dir = CrossPlatformPaths.get_user_config_dir()
    cache_dir = CrossPlatformPaths.get_user_cache_dir()
    
    print(f"Config Directory: {config_dir}")
    print(f"Cache Directory: {cache_dir}")
    print(f"Config Dir Exists: {config_dir.exists()}")
    print(f"Cache Dir Exists: {cache_dir.exists()}")
    print()

def test_formatters():
    """Test formatters with cross-platform features."""
    print("=== Formatter Test ===")
    
    # Create sample weather data
    weather_data = WeatherData(
        temperature_f=72.5,
        temperature_c=22.5,
        precipitation_probability=25,
        conditions="Partly Cloudy",
        location="Philadelphia, PA"
    )
    
    # Create sample advisory
    advisory = Advisory(
        type="Heat Advisory",
        severity="Moderate",
        description="Hot temperatures expected",
        start_time=datetime.now(),
        end_time=datetime.now(),
        url="https://example.com/advisory"
    )
    
    # Test weather formatter
    weather_formatter = WeatherFormatter(use_colors=True, temperature_unit='F')
    weather_output = weather_formatter.format_weather_data(weather_data)
    print("Weather Output:")
    print(weather_output)
    print()
    
    # Test advisory formatter
    advisory_formatter = AdvisoryFormatter(use_colors=True)
    advisory_output = advisory_formatter.format_advisories([advisory], "19102")
    print("Advisory Output:")
    print(advisory_output)
    print()

def main():
    """Run all cross-platform compatibility tests."""
    print("Weather CLI Cross-Platform Compatibility Demo")
    print("=" * 50)
    print()
    
    try:
        test_terminal_capabilities()
        test_unicode_characters()
        test_path_operations()
        test_formatters()
        
        print("✓ All cross-platform compatibility features working!")
        
    except Exception as e:
        print(f"✗ Error testing cross-platform features: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()