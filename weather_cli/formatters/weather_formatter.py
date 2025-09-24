"""Weather data formatting for terminal display."""

import sys
from typing import Optional
from weather_cli.models.data_models import WeatherData
from weather_cli.utils.terminal_utils import terminal_capabilities


class WeatherFormatter:
    """Formatter for weather data display with cross-platform terminal support."""
    
    def __init__(self, use_colors: bool = True, temperature_unit: str = 'C'):
        """
        Initialize weather formatter.
        
        Args:
            use_colors: Whether to use ANSI color codes (auto-detected if None)
            temperature_unit: Temperature unit to display ('F' or 'C')
        """
        self.use_colors = use_colors and terminal_capabilities.supports_colors
        self.temperature_unit = temperature_unit.upper()
        self.unicode_chars = terminal_capabilities.get_safe_unicode_chars()
    
    def format_weather_data(self, weather_data: WeatherData) -> str:
        """
        Format weather data for display.
        
        Args:
            weather_data: WeatherData object to format
            
        Returns:
            Formatted weather string
        """
        lines = []
        
        # Location header
        location_line = f"Weather for {weather_data.location}"
        if self.use_colors:
            location_line = f"\033[1;36m{location_line}\033[0m"  # Bold cyan
        lines.append(location_line)
        
        # Temperature
        temp_line = self._format_temperature(weather_data)
        lines.append(temp_line)
        
        # Precipitation probability
        precip_line = self._format_precipitation(weather_data.precipitation_probability)
        lines.append(precip_line)
        
        # Conditions
        conditions_line = f"Conditions: {weather_data.conditions}"
        if self.use_colors:
            conditions_line = f"\033[0;37m{conditions_line}\033[0m"  # Light gray
        lines.append(conditions_line)
        
        # Safely encode the output for the terminal
        formatted_output = "\n".join(lines)
        return terminal_capabilities.safe_encode(formatted_output)
        

    
    def _format_temperature(self, weather_data: WeatherData) -> str:
        """
        Format temperature with appropriate unit and color.
        
        Args:
            weather_data: WeatherData object
            
        Returns:
            Formatted temperature string
        """
        if self.temperature_unit == 'C':
            temp_value = weather_data.temperature_c
            unit = "°C"
        else:
            temp_value = weather_data.temperature_f
            unit = "°F"
        
        # Round to nearest integer for display
        temp_int = round(temp_value)
        degree_symbol = self.unicode_chars['degree']
        temp_str = f"Temperature: {temp_int}{degree_symbol}{unit[1:]}"  # Remove degree symbol from unit
        
        if self.use_colors:
            # Color code based on temperature (Fahrenheit scale)
            temp_f = weather_data.temperature_f
            if temp_f >= 90:
                color = "\033[1;31m"  # Bold red (hot)
            elif temp_f >= 75:
                color = "\033[1;33m"  # Bold yellow (warm)
            elif temp_f >= 60:
                color = "\033[1;32m"  # Bold green (comfortable)
            elif temp_f >= 40:
                color = "\033[1;34m"  # Bold blue (cool)
            else:
                color = "\033[1;36m"  # Bold cyan (cold)
            
            temp_str = f"{color}{temp_str}\033[0m"
        
        return temp_str
    
    def _format_precipitation(self, precipitation_probability: int) -> str:
        """
        Format precipitation probability with color coding.
        
        Args:
            precipitation_probability: Precipitation probability percentage
            
        Returns:
            Formatted precipitation string
        """
        precip_str = f"Chance of rain: {precipitation_probability}%"
        
        if self.use_colors:
            # Color code based on precipitation probability
            if precipitation_probability >= 70:
                color = "\033[1;34m"  # Bold blue (high chance)
            elif precipitation_probability >= 40:
                color = "\033[1;33m"  # Bold yellow (moderate chance)
            elif precipitation_probability >= 20:
                color = "\033[0;33m"  # Yellow (low chance)
            else:
                color = "\033[0;37m"  # Light gray (very low chance)
            
            precip_str = f"{color}{precip_str}\033[0m"
        
        return precip_str
    

    
    def format_compact_weather(self, weather_data: WeatherData) -> str:
        """
        Format weather data in a compact single-line format.
        
        Args:
            weather_data: WeatherData object to format
            
        Returns:
            Compact formatted weather string
        """
        if self.temperature_unit == 'C':
            temp_value = weather_data.temperature_c
            unit = "C"
        else:
            temp_value = weather_data.temperature_f
            unit = "F"
        
        temp_int = round(temp_value)
        degree_symbol = self.unicode_chars['degree']
        
        compact_str = (f"{weather_data.location}: {temp_int}{degree_symbol}{unit}, "
                      f"{weather_data.precipitation_probability}% rain, "
                      f"{weather_data.conditions}")
        
        return terminal_capabilities.safe_encode(compact_str)