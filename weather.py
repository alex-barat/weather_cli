#!/usr/bin/env python3
"""
Weather CLI Script

A cross-platform command-line weather script that retrieves current temperature 
and chance of rain for a specified zip code.
"""

import sys
import asyncio
import concurrent.futures
from typing import Optional, Tuple, List

from weather_cli.models.data_models import Location, WeatherData, Advisory
from weather_cli.services.location_service import LocationService, LocationNotFoundError
from weather_cli.services.weather_service import WeatherService, WeatherDataNotFoundError
from weather_cli.services.alert_service import AlertService
from weather_cli.services.api_client import APIClientError, NetworkError, ServiceUnavailableError, RateLimitError
from weather_cli.config.config_manager import ConfigManager, ConfigurationError
from weather_cli.formatters.output_formatter import OutputFormatter
from weather_cli.utils.input_validation import WeatherArgumentParser, validate_zip_code_input
from weather_cli.utils.error_handler import ErrorHandler, NetworkConnectivityChecker


def main():
    """Main entry point for the weather CLI script."""
    zip_code = None  # Initialize zip_code for error handling
    
    try:
        # Parse command-line arguments
        parser = WeatherArgumentParser()
        args = parser.parse_args()
        
        # Handle configuration mode
        if args.config:
            handle_config_mode()
            return
        
        # Get zip code (from args or config)
        zip_code = get_zip_code(args.zip_code)
        if not zip_code:
            print("Error: No zip code provided and no default zip code configured.", file=sys.stderr)
            print("Use 'weather --config' to set a default zip code.", file=sys.stderr)
            sys.exit(1)
        
        # Check network connectivity before making API calls
        if not NetworkConnectivityChecker.is_connected():
            diagnostic = NetworkConnectivityChecker.diagnose_connectivity_issue()
            print(diagnostic, file=sys.stderr)
            sys.exit(2)
        
        # Initialize services
        location_service = LocationService()
        weather_service = WeatherService()
        alert_service = AlertService()
        
        # Initialize output formatter
        output_formatter = OutputFormatter()
        
        # Orchestrate weather data retrieval with enhanced error handling
        weather_data, advisories, partial_data_warning = get_weather_and_advisories_enhanced(
            zip_code, location_service, weather_service, alert_service
        )
        
        # Handle partial data scenarios
        if partial_data_warning:
            ErrorHandler.print_warning(partial_data_warning)
        
        # Format and display results
        if weather_data or advisories:
            if weather_data and advisories:
                report = output_formatter.format_complete_weather_report(
                    weather_data, advisories, zip_code
                )
            elif weather_data:
                report = output_formatter.format_weather_only(weather_data)
            else:  # advisories only
                report = output_formatter.format_advisories_only(advisories, zip_code)
            
            print(report)
        else:
            # No data available at all
            message = ErrorHandler.ERROR_MESSAGES['no_data_available'].format(
                zip_code=zip_code
            )
            print(message, file=sys.stderr)
            sys.exit(6)
    
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.", file=sys.stderr)
        sys.exit(130)  # Standard exit code for SIGINT
    except (LocationNotFoundError, WeatherDataNotFoundError, NetworkError, 
            ServiceUnavailableError, RateLimitError, ConfigurationError, 
            ValueError, APIClientError) as e:
        # Handle known errors with specific messages
        ErrorHandler.print_error_and_exit(e, zip_code)
    except Exception as e:
        # Catch any unexpected errors
        ErrorHandler.print_error_and_exit(e, zip_code)


def handle_config_mode():
    """Handle configuration mode for setting default zip code."""
    try:
        config_manager = ConfigManager()
        
        print("Weather CLI Configuration")
        print("=" * 25)
        
        # Show current default if exists
        current_default = config_manager.get_default_zip_code()
        if current_default:
            print(f"Current default zip code: {current_default}")
        else:
            print("No default zip code configured.")
        
        # Get new default zip code
        while True:
            zip_input = input("\nEnter new default zip code (or press Enter to cancel): ").strip()
            
            if not zip_input:
                print("Configuration cancelled.")
                return
            
            try:
                validated_zip = validate_zip_code_input(zip_input)
                config_manager.update_default_zip_code(validated_zip)
                print(f"Default zip code set to: {validated_zip}")
                break
            except ValueError as e:
                ErrorHandler.print_error_and_exit(e, zip_input)
    
    except ConfigurationError as e:
        ErrorHandler.print_error_and_exit(e)
    except (EOFError, KeyboardInterrupt):
        print("\nConfiguration cancelled.", file=sys.stderr)
        sys.exit(130)


def get_zip_code(arg_zip_code: Optional[str]) -> Optional[str]:
    """
    Get zip code from arguments or configuration.
    
    Args:
        arg_zip_code: Zip code from command-line arguments
        
    Returns:
        Zip code to use, or None if none available
    """
    if arg_zip_code:
        return arg_zip_code
    
    try:
        config_manager = ConfigManager()
        return config_manager.get_default_zip_code()
    except ConfigurationError:
        # If config is corrupted, continue without default
        return None


def get_weather_and_advisories_enhanced(
    zip_code: str,
    location_service: LocationService,
    weather_service: WeatherService,
    alert_service: AlertService
) -> Tuple[Optional[WeatherData], List[Advisory], Optional[str]]:
    """
    Orchestrate weather data and advisory retrieval with enhanced error handling.
    
    Args:
        zip_code: Zip code to get weather for
        location_service: Location resolution service
        weather_service: Weather data service
        alert_service: Weather advisory service
        
    Returns:
        Tuple of (WeatherData, List[Advisory], partial_data_warning)
        
    Raises:
        LocationNotFoundError: If zip code cannot be resolved
        NetworkError: For network connectivity issues
        ServiceUnavailableError: If weather service is unavailable
        RateLimitError: If API rate limits are exceeded
        APIClientError: For other API errors
    """
    # Step 1: Resolve location (required for both weather and advisories)
    print(f"Getting weather for {zip_code}...", end="", flush=True)
    location = resolve_location(zip_code, location_service)
    print(" ✓")
    
    # Step 2: Fetch weather data and advisories with fallback behavior
    weather_data, advisories = fetch_weather_and_advisories_with_fallback(
        location, weather_service, alert_service
    )
    
    # Step 3: Determine if we have partial data and generate warning
    partial_data_warning = ErrorHandler.get_partial_data_message(
        has_weather=weather_data is not None,
        has_advisories=len(advisories) > 0
    )
    
    return weather_data, advisories, partial_data_warning


def resolve_location(zip_code: str, location_service: LocationService) -> Location:
    """
    Resolve zip code to location with error handling.
    
    Args:
        zip_code: Zip code to resolve
        location_service: Location service instance
        
    Returns:
        Location object
        
    Raises:
        LocationNotFoundError: If zip code cannot be resolved
        APIClientError: For network or service errors
    """
    try:
        return location_service.resolve_zip_code(zip_code)
    except LocationNotFoundError:
        raise
    except APIClientError:
        raise


def fetch_weather_and_advisories_with_fallback(
    location: Location,
    weather_service: WeatherService,
    alert_service: AlertService
) -> Tuple[Optional[WeatherData], List[Advisory]]:
    """
    Fetch weather data and advisories with fallback behavior for partial failures.
    
    Args:
        location: Location object
        weather_service: Weather service instance
        alert_service: Alert service instance
        
    Returns:
        Tuple of (WeatherData, List[Advisory])
    """
    weather_data = None
    advisories = []
    
    # Use ThreadPoolExecutor for concurrent API calls
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        # Submit both tasks
        weather_future = executor.submit(fetch_weather_data_safe, location, weather_service)
        advisory_future = executor.submit(fetch_advisories_safe, location, alert_service)
        
        # Get weather data result with error handling
        weather_data, weather_error = weather_future.result()
        
        # Get advisories result with error handling
        advisories, advisory_error = advisory_future.result()
        
        # If both failed with network errors, re-raise the network error
        if weather_error and advisory_error:
            if isinstance(weather_error, (NetworkError, ServiceUnavailableError, RateLimitError)):
                raise weather_error
            elif isinstance(advisory_error, (NetworkError, ServiceUnavailableError, RateLimitError)):
                raise advisory_error
    
    return weather_data, advisories


def fetch_weather_data_safe(location: Location, weather_service: WeatherService) -> Tuple[Optional[WeatherData], Optional[Exception]]:
    """
    Safely fetch weather data with error capture.
    
    Args:
        location: Location object
        weather_service: Weather service instance
        
    Returns:
        Tuple of (WeatherData or None, Exception or None)
    """
    try:
        weather_data = weather_service.get_current_weather(location)
        return weather_data, None
    except Exception as e:
        return None, e


def fetch_advisories_safe(location: Location, alert_service: AlertService) -> Tuple[List[Advisory], Optional[Exception]]:
    """
    Safely fetch weather advisories with error capture.
    
    Args:
        location: Location object
        alert_service: Alert service instance
        
    Returns:
        Tuple of (List of Advisory objects, Exception or None)
    """
    try:
        advisories = alert_service.get_active_advisories(location)
        return advisories, None
    except Exception as e:
        return [], e


if __name__ == "__main__":
    main()