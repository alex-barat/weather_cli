"""Comprehensive error handling utilities for weather CLI application."""

import sys
import socket
import urllib.error
from typing import Optional, Dict, Any
from weather_cli.services.api_client import (
    APIClientError, NetworkError, ServiceUnavailableError, 
    RateLimitError, InvalidResponseError
)
from weather_cli.services.location_service import LocationNotFoundError
from weather_cli.services.weather_service import WeatherDataNotFoundError
from weather_cli.config.config_manager import ConfigurationError


class ErrorHandler:
    """Centralized error handling with specific user-friendly messages."""
    
    # Error message templates
    ERROR_MESSAGES = {
        'network_connectivity': (
            "Unable to connect to weather service.\n"
            "Please check your internet connection and try again."
        ),
        'network_timeout': (
            "Request timed out while connecting to weather service.\n"
            "Please check your internet connection and try again."
        ),
        'dns_resolution': (
            "Unable to resolve weather service hostname.\n"
            "Please check your internet connection and DNS settings."
        ),
        'service_unavailable': (
            "Weather service is temporarily unavailable.\n"
            "Please try again later."
        ),
        'rate_limit': (
            "Too many requests to weather service.\n"
            "Please wait a moment and try again."
        ),
        'location_not_found': (
            "Zip code {zip_code} not found.\n"
            "Please verify the zip code and try again."
        ),
        'weather_data_unavailable': (
            "Weather data not available for {location}.\n"
            "This location may not have a nearby weather station."
        ),
        'invalid_zip_format': (
            "Invalid zip code format: {zip_code}\n"
            "Please use 5-digit (12345) or 5+4 format (12345-6789)."
        ),
        'configuration_error': (
            "Configuration file error: {error}\n"
            "Try running 'weather --config' to reset your settings."
        ),
        'partial_data_weather_only': (
            "Weather advisories could not be retrieved.\n"
            "Showing weather data only."
        ),
        'partial_data_advisories_only': (
            "Current weather data could not be retrieved.\n"
            "Showing weather advisories only."
        ),
        'no_data_available': (
            "Unable to retrieve weather data or advisories for {zip_code}.\n"
            "Please try again later or verify the zip code."
        ),
        'unexpected_error': (
            "An unexpected error occurred: {error}\n"
            "Please try again or report this issue."
        )
    }
    
    @classmethod
    def handle_error(cls, error: Exception, zip_code: Optional[str] = None, 
                    location: Optional[str] = None) -> tuple[str, int]:
        """
        Handle an error and return appropriate message and exit code.
        
        Args:
            error: The exception that occurred
            zip_code: Optional zip code context
            location: Optional location context
            
        Returns:
            Tuple of (error_message, exit_code)
        """
        if isinstance(error, NetworkError):
            return cls._handle_network_error(error), 2
        elif isinstance(error, ServiceUnavailableError):
            return cls.ERROR_MESSAGES['service_unavailable'], 3
        elif isinstance(error, RateLimitError):
            return cls.ERROR_MESSAGES['rate_limit'], 4
        elif isinstance(error, LocationNotFoundError):
            message = cls.ERROR_MESSAGES['location_not_found'].format(
                zip_code=zip_code or 'unknown'
            )
            return message, 5
        elif isinstance(error, WeatherDataNotFoundError):
            message = cls.ERROR_MESSAGES['weather_data_unavailable'].format(
                location=location or zip_code or 'unknown location'
            )
            return message, 6
        elif isinstance(error, ConfigurationError):
            message = cls.ERROR_MESSAGES['configuration_error'].format(
                error=str(error)
            )
            return message, 7
        elif isinstance(error, ValueError) and 'zip code' in str(error).lower():
            message = cls.ERROR_MESSAGES['invalid_zip_format'].format(
                zip_code=zip_code or 'unknown'
            )
            return message, 1
        elif isinstance(error, InvalidResponseError):
            # Check if it's a location-related error
            if 'not found' in str(error).lower() and zip_code:
                message = cls.ERROR_MESSAGES['location_not_found'].format(
                    zip_code=zip_code
                )
                return message, 5
            else:
                message = cls.ERROR_MESSAGES['unexpected_error'].format(
                    error=str(error)
                )
                return message, 8
        else:
            message = cls.ERROR_MESSAGES['unexpected_error'].format(
                error=str(error)
            )
            return message, 8
    
    @classmethod
    def _handle_network_error(cls, error: NetworkError) -> str:
        """
        Handle network errors with specific messaging based on error type.
        
        Args:
            error: NetworkError instance
            
        Returns:
            Appropriate error message
        """
        error_str = str(error).lower()
        
        if 'timeout' in error_str or 'timed out' in error_str:
            return cls.ERROR_MESSAGES['network_timeout']
        elif 'name resolution' in error_str or 'dns' in error_str or 'resolve hostname' in error_str:
            return cls.ERROR_MESSAGES['dns_resolution']
        else:
            return cls.ERROR_MESSAGES['network_connectivity']
    
    @classmethod
    def check_network_connectivity(cls) -> bool:
        """
        Check basic network connectivity.
        
        Returns:
            True if network appears to be available, False otherwise
        """
        try:
            # Try to connect to a reliable DNS server
            socket.create_connection(("8.8.8.8", 53), timeout=5)
            return True
        except (socket.error, OSError):
            return False
    
    @classmethod
    def get_partial_data_message(cls, has_weather: bool, has_advisories: bool) -> Optional[str]:
        """
        Get appropriate message for partial data scenarios.
        
        Args:
            has_weather: Whether weather data is available
            has_advisories: Whether advisory data is available
            
        Returns:
            Warning message for partial data, or None if both are available
        """
        if has_weather and not has_advisories:
            return cls.ERROR_MESSAGES['partial_data_weather_only']
        elif not has_weather and has_advisories:
            return cls.ERROR_MESSAGES['partial_data_advisories_only']
        elif not has_weather and not has_advisories:
            return None  # This should be handled as a complete failure
        else:
            return None  # Both available, no warning needed
    
    @classmethod
    def print_error_and_exit(cls, error: Exception, zip_code: Optional[str] = None,
                           location: Optional[str] = None) -> None:
        """
        Print error message and exit with appropriate code.
        
        Args:
            error: The exception that occurred
            zip_code: Optional zip code context
            location: Optional location context
        """
        message, exit_code = cls.handle_error(error, zip_code, location)
        print(message, file=sys.stderr)
        sys.exit(exit_code)
    
    @classmethod
    def print_warning(cls, message: str) -> None:
        """
        Print a warning message to stderr.
        
        Args:
            message: Warning message to print
        """
        print(f"Warning: {message}", file=sys.stderr)


class NetworkConnectivityChecker:
    """Utility class for checking network connectivity."""
    
    @staticmethod
    def is_connected() -> bool:
        """
        Check if the system has internet connectivity.
        
        Returns:
            True if connected, False otherwise
        """
        return ErrorHandler.check_network_connectivity()
    
    @staticmethod
    def check_dns_resolution(hostname: str = "api.weather.gov") -> bool:
        """
        Check if DNS resolution is working for a specific hostname.
        
        Args:
            hostname: Hostname to test DNS resolution for
            
        Returns:
            True if DNS resolution works, False otherwise
        """
        try:
            socket.gethostbyname(hostname)
            return True
        except (socket.gaierror, OSError):
            return False
    
    @staticmethod
    def diagnose_connectivity_issue() -> str:
        """
        Diagnose network connectivity issues and provide specific guidance.
        
        Returns:
            Diagnostic message with specific guidance
        """
        if not NetworkConnectivityChecker.is_connected():
            return (
                "No internet connection detected.\n"
                "Please check your network connection and try again."
            )
        elif not NetworkConnectivityChecker.check_dns_resolution():
            return (
                "Internet connection detected but DNS resolution failed.\n"
                "Please check your DNS settings or try again later."
            )
        else:
            return (
                "Network connectivity appears normal.\n"
                "The weather service may be temporarily unavailable."
            )