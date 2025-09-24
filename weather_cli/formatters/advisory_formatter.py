"""Weather advisory formatting for terminal display."""

import sys
from typing import List, Dict
from datetime import datetime
from weather_cli.models.data_models import Advisory
from weather_cli.utils.terminal_utils import terminal_capabilities


class AdvisoryFormatter:
    """Formatter for weather advisories with grouping and cross-platform terminal support."""
    
    def __init__(self, use_colors: bool = True):
        """
        Initialize advisory formatter.
        
        Args:
            use_colors: Whether to use ANSI color codes (auto-detected if None)
        """
        self.use_colors = use_colors and terminal_capabilities.supports_colors
        self.unicode_chars = terminal_capabilities.get_safe_unicode_chars()
    
    def format_advisories(self, advisories: List[Advisory], zip_code: str) -> str:
        """
        Format list of advisories for display.
        
        Args:
            advisories: List of Advisory objects
            zip_code: Zip code for the location
            
        Returns:
            Formatted advisories string
        """
        if not advisories:
            return self._format_no_advisories(zip_code)
        
        lines = []
        
        # Header
        header = f"Active Weather Advisories for {zip_code}"
        if self.use_colors:
            header = f"\033[1;35m{header}\033[0m"  # Bold magenta
        lines.append(header)
        lines.append("")  # Empty line
        
        # Group advisories by severity and format
        grouped_advisories = self._group_by_severity(advisories)
        
        for severity, advisory_list in grouped_advisories.items():
            if advisory_list:
                severity_section = self._format_severity_section(severity, advisory_list)
                lines.append(severity_section)
                lines.append("")  # Empty line between sections
        
        formatted_output = "\n".join(lines).rstrip()  # Remove trailing newline
        return terminal_capabilities.safe_encode(formatted_output)
    
    def format_advisories_by_type(self, advisories: List[Advisory], zip_code: str) -> str:
        """
        Format advisories grouped by type instead of severity.
        
        Args:
            advisories: List of Advisory objects
            zip_code: Zip code for the location
            
        Returns:
            Formatted advisories string grouped by type
        """
        if not advisories:
            return self._format_no_advisories(zip_code)
        
        lines = []
        
        # Header
        header = f"Active Weather Advisories for {zip_code}"
        if self.use_colors:
            header = f"\033[1;35m{header}\033[0m"  # Bold magenta
        lines.append(header)
        lines.append("")  # Empty line
        
        # Group advisories by type and format
        grouped_advisories = self._group_by_type(advisories)
        
        for advisory_type, advisory_list in grouped_advisories.items():
            if advisory_list:
                type_section = self._format_type_section(advisory_type, advisory_list)
                lines.append(type_section)
                lines.append("")  # Empty line between sections
        
        formatted_output = "\n".join(lines).rstrip()  # Remove trailing newline
        return terminal_capabilities.safe_encode(formatted_output)
    
    def _format_no_advisories(self, zip_code: str) -> str:
        """
        Format message when no advisories are active.
        
        Args:
            zip_code: Zip code for the location
            
        Returns:
            Formatted no advisories message
        """
        message = f"No active advisories for {zip_code}"
        if self.use_colors:
            message = f"\033[0;32m{message}\033[0m"  # Green
        return message
    
    def _format_severity_section(self, severity: str, advisories: List[Advisory]) -> str:
        """
        Format a section of advisories with the same severity.
        
        Args:
            severity: Severity level
            advisories: List of advisories with this severity
            
        Returns:
            Formatted severity section
        """
        lines = []
        
        # Severity header
        severity_header = f"{severity} ({len(advisories)})"
        if self.use_colors:
            color = self._get_severity_color(severity)
            severity_header = f"{color}{severity_header}\033[0m"
        lines.append(severity_header)
        
        # Format each advisory in this severity group
        for advisory in advisories:
            advisory_lines = self._format_single_advisory(advisory)
            lines.extend(advisory_lines)
            lines.append("")  # Empty line between advisories
        
        formatted_output = "\n".join(lines).rstrip()  # Remove trailing newline
        return terminal_capabilities.safe_encode(formatted_output)
    
    def _format_type_section(self, advisory_type: str, advisories: List[Advisory]) -> str:
        """
        Format a section of advisories with the same type.
        
        Args:
            advisory_type: Advisory type
            advisories: List of advisories with this type
            
        Returns:
            Formatted type section
        """
        lines = []
        
        # Type header
        type_header = f"{advisory_type} ({len(advisories)})"
        if self.use_colors:
            type_header = f"\033[1;33m{type_header}\033[0m"  # Bold yellow
        lines.append(type_header)
        
        # Format each advisory in this type group
        for advisory in advisories:
            advisory_lines = self._format_single_advisory(advisory)
            lines.extend(advisory_lines)
            lines.append("")  # Empty line between advisories
        
        formatted_output = "\n".join(lines).rstrip()  # Remove trailing newline
        return terminal_capabilities.safe_encode(formatted_output)
    
    def _format_single_advisory(self, advisory: Advisory) -> List[str]:
        """
        Format a single advisory.
        
        Args:
            advisory: Advisory object to format
            
        Returns:
            List of formatted lines for the advisory
        """
        lines = []
        
        # Advisory type and severity
        type_line = f"  • {advisory.type}"
        if advisory.severity and advisory.severity != "Unknown":
            type_line += f" ({advisory.severity})"
        
        if self.use_colors:
            color = self._get_severity_color(advisory.severity)
            type_line = f"{color}{type_line}\033[0m"
        lines.append(type_line)
        
        # Time range
        time_line = self._format_time_range(advisory.start_time, advisory.end_time)
        if time_line:
            lines.append(f"    Time: {time_line}")
        
        # Description (truncated if too long)
        if advisory.description:
            description = self._truncate_description(advisory.description)
            lines.append(f"    {description}")
        
        # URL for full details
        if advisory.url:
            url_line = f"    Details: {advisory.url}"
            if self.use_colors:
                url_line = f"\033[0;34m{url_line}\033[0m"  # Blue
            lines.append(url_line)
        
        return lines
    
    def _format_time_range(self, start_time: datetime, end_time: datetime) -> str:
        """
        Format time range for advisory.
        
        Args:
            start_time: Advisory start time
            end_time: Advisory end time
            
        Returns:
            Formatted time range string
        """
        if not start_time and not end_time:
            return ""
        
        if start_time and end_time:
            start_str = start_time.strftime("%m/%d %I:%M %p")
            end_str = end_time.strftime("%m/%d %I:%M %p")
            return f"{start_str} - {end_str}"
        elif start_time:
            start_str = start_time.strftime("%m/%d %I:%M %p")
            return f"From {start_str}"
        elif end_time:
            end_str = end_time.strftime("%m/%d %I:%M %p")
            return f"Until {end_str}"
        
        return ""
    
    def _truncate_description(self, description: str, max_length: int = 100) -> str:
        """
        Truncate description if it's too long.
        
        Args:
            description: Advisory description
            max_length: Maximum length for description
            
        Returns:
            Truncated description
        """
        if len(description) <= max_length:
            return description
        
        # Find a good break point (space) near the max length
        truncated = description[:max_length]
        last_space = truncated.rfind(' ')
        
        if last_space > max_length * 0.8:  # If space is reasonably close to end
            return description[:last_space] + "..."
        else:
            return truncated + "..."
    
    def _group_by_severity(self, advisories: List[Advisory]) -> Dict[str, List[Advisory]]:
        """
        Group advisories by severity level.
        
        Args:
            advisories: List of Advisory objects
            
        Returns:
            Dictionary with severity levels as keys
        """
        severity_order = ['Extreme', 'Severe', 'Moderate', 'Minor', 'Unknown']
        grouped = {severity: [] for severity in severity_order}
        
        for advisory in advisories:
            severity = advisory.severity if advisory.severity else 'Unknown'
            if severity not in grouped:
                grouped['Unknown'].append(advisory)
            else:
                grouped[severity].append(advisory)
        
        # Return only non-empty groups in order
        return {k: v for k, v in grouped.items() if v}
    
    def _group_by_type(self, advisories: List[Advisory]) -> Dict[str, List[Advisory]]:
        """
        Group advisories by type.
        
        Args:
            advisories: List of Advisory objects
            
        Returns:
            Dictionary with advisory types as keys
        """
        grouped = {}
        
        for advisory in advisories:
            advisory_type = advisory.type if advisory.type else 'Unknown Advisory'
            if advisory_type not in grouped:
                grouped[advisory_type] = []
            grouped[advisory_type].append(advisory)
        
        # Sort by type name for consistent display
        return dict(sorted(grouped.items()))
    
    def _get_severity_color(self, severity: str) -> str:
        """
        Get ANSI color code for severity level.
        
        Args:
            severity: Severity level
            
        Returns:
            ANSI color code
        """
        if not self.use_colors:
            return ""
        
        severity_colors = {
            'Extreme': '\033[1;31m',    # Bold red
            'Severe': '\033[1;91m',     # Bold bright red
            'Moderate': '\033[1;33m',   # Bold yellow
            'Minor': '\033[1;32m',      # Bold green
            'Unknown': '\033[0;37m'     # Light gray
        }
        
        return severity_colors.get(severity, '\033[0;37m')
