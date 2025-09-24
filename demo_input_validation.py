#!/usr/bin/env python3
"""Demo script to test input validation and argument parsing."""

import sys
from weather_cli.utils.input_validation import WeatherArgumentParser


def main():
    """Demonstrate the argument parser functionality."""
    parser = WeatherArgumentParser()
    
    try:
        args = parser.parse_args()
        
        print("Parsed arguments:")
        print(f"  zip_code: {args.zip_code}")
        print(f"  config: {args.config}")
        
        if args.zip_code:
            print(f"\nWeather lookup would be performed for zip code: {args.zip_code}")
        elif args.config:
            print("\nConfiguration mode would be activated")
        else:
            print("\nDefault zip code would be used")
            
    except SystemExit as e:
        # This is expected for --help, --version, or invalid input
        sys.exit(e.code)


if __name__ == "__main__":
    main()