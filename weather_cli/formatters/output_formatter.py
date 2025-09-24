"""Main output formatter that combines weather and advisory data."""

from typing import List, Optional
from weather_cli.models.data_models import WeatherData, Advisory
from weather_cli.formatters.weather_formatter import WeatherFormatter
from weather_cli.formatters.advisory_formatter import AdvisoryFormatter
from weather_cli.utils.terminal_utils import terminal_capabilities


class OutputFormatter:
    """Main formatter that combines weather data and advisories for terminal display."""
    
    def __init__(self, use_colors: bool = True, temperature_unit: str = 'C', 
                 group_advisories_by: str = 'severity'):
        """
        Initialize output formatter.
        
        Args:
            use_colors: Whether to use ANSI color codes
            temperature_unit: Temperature unit to display ('F' or 'C')
            group_advisories_by: How to group advisories ('severity' or 'type')
        """
        # Auto-detect color support if not explicitly disabled
        actual_use_colors = use_colors and terminal_capabilities.supports_colors
        
        self.weather_formatter = WeatherFormatter(use_colors=actual_use_colors, 
                                                temperature_unit=temperature_unit)
        self.advisory_formatter = AdvisoryFormatter(use_colors=actual_use_colors)
        self.group_advisories_by = group_advisories_by
    
    def format_complete_weather_report(self, weather_data: WeatherData, 
                                     advisories: List[Advisory],
                                     zip_code: str) -> str:
        """
        Format complete weather report with weather data and advisories.
        
        Args:
            weather_data: WeatherData object
            advisories: List of Advisory objects
            zip_code: Zip code for the location
            
        Returns:
            Complete formatted weather report
        """
        lines = []
        
        # Format weather data
        weather_section = self.weather_formatter.format_weather_data(weather_data)
        lines.append(weather_section)
        
        # Add separator
        lines.append("")  # Empty line
        
        # Format advisories
        if self.group_advisories_by == 'type':
            advisory_section = self.advisory_formatter.format_advisories_by_type(
                advisories, zip_code)
        else:
            advisory_section = self.advisory_formatter.format_advisories(
                advisories, zip_code)
        
        lines.append(advisory_section)
        
        return "\n".join(lines)
    
    def format_weather_only(self, weather_data: WeatherData) -> str:
        """
        Format weather data only (no advisories).
        
        Args:
            weather_data: WeatherData object
            
        Returns:
            Formatted weather data
        """
        return self.weather_formatter.format_weather_data(weather_data)
    
    def format_advisories_only(self, advisories: List[Advisory], zip_code: str) -> str:
        """
        Format advisories only (no weather data).
        
        Args:
            advisories: List of Advisory objects
            zip_code: Zip code for the location
            
        Returns:
            Formatted advisories
        """
        if self.group_advisories_by == 'type':
            return self.advisory_formatter.format_advisories_by_type(advisories, zip_code)
        else:
            return self.advisory_formatter.format_advisories(advisories, zip_code)
    
    def format_compact_report(self, weather_data: WeatherData, 
                            advisories: List[Advisory]) -> str:
        """
        Format a compact single-line weather report.
        
        Args:
            weather_data: WeatherData object
            advisories: List of Advisory objects
            
        Returns:
            Compact formatted report
        """
        # Get compact weather format
        weather_line = self.weather_formatter.format_compact_weather(weather_data)
        
        # Add advisory count if any
        if advisories:
            advisory_count = len(advisories)
            severe_count = len([a for a in advisories if a.severity in ['Extreme', 'Severe']])
            
            if severe_count > 0:
                weather_line += f" | {severe_count} severe advisory(ies)"
            else:
                weather_line += f" | {advisory_count} advisory(ies)"
        
        return weather_line
    
    def format_error_message(self, error_message: str, zip_code: Optional[str] = None) -> str:
        """
        Format error message for display.
        
        Args:
            error_message: Error message to display
            zip_code: Optional zip code context
            
        Returns:
            Formatted error message
        """
        if zip_code:
            message = f"Error for {zip_code}: {error_message}"
        else:
            message = f"Error: {error_message}"
        
        # Add color if supported
        if self.weather_formatter.use_colors:
            message = f"\033[1;31m{message}\033[0m"  # Bold red
        
        return message
    
    def set_temperature_unit(self, unit: str) -> None:
        """
        Change the temperature unit for display.
        
        Args:
            unit: Temperature unit ('F' or 'C')
        """
        self.weather_formatter.temperature_unit = unit.upper()
    
    def set_advisory_grouping(self, group_by: str) -> None:
        """
        Change how advisories are grouped.
        
        Args:
            group_by: Grouping method ('severity' or 'type')
        """
        if group_by in ['severity', 'type']:
            self.group_advisories_by = group_by
    
    def disable_colors(self) -> None:
        """Disable color output for both weather and advisory formatters."""
        self.weather_formatter.use_colors = False
        self.advisory_formatter.use_colors = False
    
    def enable_colors(self) -> None:
        """Enable color output for both weather and advisory formatters."""
        self.weather_formatter.use_colors = True
        self.advisory_formatter.use_colors = True