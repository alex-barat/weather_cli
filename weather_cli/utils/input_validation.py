"""Input validation utilities for weather CLI application."""

import re
import argparse
import sys
from typing import Optional


class ZipCodeValidator:
    """Validates zip code formats."""
    
    # Regex patterns for zip code validation
    ZIP_5_DIGIT = re.compile(r'^\d{5}$')
    ZIP_PLUS_4 = re.compile(r'^\d{5}-\d{4}$')
    
    @classmethod
    def is_valid_zip_code(cls, zip_code: str) -> bool:
        """
        Validate zip code format.
        
        Args:
            zip_code: The zip code string to validate
            
        Returns:
            True if zip code is in valid format (5-digit or 5+4), False otherwise
        """
        if not zip_code or not isinstance(zip_code, str):
            return False
            
        zip_code = zip_code.strip()
        return bool(cls.ZIP_5_DIGIT.match(zip_code) or cls.ZIP_PLUS_4.match(zip_code))
    
    @classmethod
    def normalize_zip_code(cls, zip_code: str) -> str:
        """
        Normalize zip code by removing extra whitespace.
        
        Args:
            zip_code: The zip code string to normalize
            
        Returns:
            Normalized zip code string
        """
        if not isinstance(zip_code, str):
            return ""
        return zip_code.strip() if zip_code else ""


class WeatherArgumentParser:
    """Command-line argument parser for weather CLI."""
    
    def __init__(self):
        self.parser = self._create_parser()
    
    def _create_parser(self) -> argparse.ArgumentParser:
        """Create and configure the argument parser."""
        parser = argparse.ArgumentParser(
            prog='weather',
            description='Get current weather conditions and advisories for a zip code',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  weather                    # Use default zip code
  weather 12345             # Get weather for zip code 12345
  weather 12345-6789        # Get weather for zip code with +4 extension
  weather --config          # Set default zip code

Supported zip code formats:
  - 5-digit: 12345
  - 5+4 digit: 12345-6789
            """
        )
        
        parser.add_argument(
            'zip_code',
            nargs='?',
            help='Zip code to get weather for (5-digit or 5+4 format)'
        )
        
        parser.add_argument(
            '--config',
            action='store_true',
            help='Set default zip code configuration'
        )
        
        parser.add_argument(
            '--version',
            action='version',
            version='%(prog)s 1.0.0'
        )
        
        return parser
    
    def parse_args(self, args: Optional[list] = None) -> argparse.Namespace:
        """
        Parse command-line arguments with validation.
        
        Args:
            args: List of arguments to parse (defaults to sys.argv)
            
        Returns:
            Parsed arguments namespace
            
        Raises:
            SystemExit: If arguments are invalid or help is requested
        """
        parsed_args = self.parser.parse_args(args)
        
        # Validate zip code if provided
        if parsed_args.zip_code:
            normalized_zip = ZipCodeValidator.normalize_zip_code(parsed_args.zip_code)
            
            if not ZipCodeValidator.is_valid_zip_code(normalized_zip):
                self._print_zip_code_error(parsed_args.zip_code)
                sys.exit(1)
            
            parsed_args.zip_code = normalized_zip
        
        return parsed_args
    
    def _print_zip_code_error(self, invalid_zip: str) -> None:
        """Print error message for invalid zip code format."""
        print(f"Error: Invalid zip code format '{invalid_zip}'", file=sys.stderr)
        print("\nValid zip code formats:", file=sys.stderr)
        print("  - 5-digit: 12345", file=sys.stderr)
        print("  - 5+4 digit: 12345-6789", file=sys.stderr)
        print("\nUse 'weather --help' for more information.", file=sys.stderr)


def validate_zip_code_input(zip_code: str) -> str:
    """
    Validate and normalize zip code input.
    
    Args:
        zip_code: Raw zip code input
        
    Returns:
        Normalized zip code
        
    Raises:
        ValueError: If zip code format is invalid
    """
    normalized = ZipCodeValidator.normalize_zip_code(zip_code)
    
    if not ZipCodeValidator.is_valid_zip_code(normalized):
        raise ValueError(f"Invalid zip code format: {zip_code}")
    
    return normalized