# Design Document

## Overview

The weather CLI script will be implemented in Python for maximum cross-platform compatibility. Python is available on macOS, Windows, and Linux with consistent behavior and excellent HTTP client libraries. The script will use the National Weather Service (NWS) API, which is free, reliable, and provides comprehensive weather data including advisories for US zip codes.

## Architecture

The script follows a simple command-line architecture with the following flow:

1. **Input Processing**: Parse command-line arguments and validate zip code
2. **Location Resolution**: Convert zip code to geographic coordinates using NWS geocoding
3. **Data Retrieval**: Fetch current weather and advisory data from NWS API endpoints
4. **Data Processing**: Parse and format weather data and advisories
5. **Output Formatting**: Display formatted results to the user

```mermaid
graph TD
    A[CLI Input] --> B[Argument Parser]
    B --> C[Zip Code Validator]
    C --> D[NWS Geocoding API]
    D --> E[NWS Weather API]
    D --> F[NWS Alerts API]
    E --> G[Data Formatter]
    F --> G
    G --> H[Console Output]
```

## Components and Interfaces

### Main Script (`weather.py`)

- Entry point handling command-line arguments
- Orchestrates the weather data retrieval and display process
- Handles top-level error catching and user-friendly error messages

### Configuration Module

- Stores default zip code configuration
- Manages API endpoints and timeout settings
- Handles cross-platform path resolution for config files

### Weather Service Module

- **LocationService**: Converts zip codes to lat/lon coordinates
- **WeatherService**: Retrieves current weather conditions
- **AlertService**: Fetches active weather advisories
- **APIClient**: Handles HTTP requests with proper error handling and retries

### Data Models

- **WeatherData**: Temperature, precipitation probability, conditions
- **Advisory**: Type, severity, description, time range, URL
- **Location**: Zip code, coordinates, city/state information

### Formatter Module

- **WeatherFormatter**: Formats temperature and precipitation data
- **AdvisoryFormatter**: Groups and formats weather advisories
- **OutputFormatter**: Combines all data into user-friendly console output

## Data Models

### WeatherData

```python
@dataclass
class WeatherData:
    temperature_f: float
    temperature_c: float
    precipitation_probability: int
    conditions: str
    location: str
```

### Advisory

```python
@dataclass
class Advisory:
    type: str  # "Heat Advisory", "Winter Storm Warning", etc.
    severity: str  # "Minor", "Moderate", "Severe", "Extreme"
    description: str  # Brief description
    start_time: datetime
    end_time: datetime
    url: str  # Link to full advisory
```

### Location

```python
@dataclass
class Location:
    zip_code: str
    latitude: float
    longitude: float
    city: str
    state: str
```

## API Integration

### National Weather Service API

The script will use three NWS API endpoints:

1. **Geocoding API**: `https://geocoding.geo.census.gov/geocoder/locations/onelineaddress`

   - Converts zip code to coordinates
   - Returns city/state information

2. **Points API**: `https://api.weather.gov/points/{lat},{lon}`

   - Gets forecast office and grid coordinates
   - Returns forecast and observation station URLs

3. **Current Observations**: `https://api.weather.gov/stations/{stationId}/observations/latest`

   - Provides current temperature and conditions

4. **Active Alerts**: `https://api.weather.gov/alerts/active`
   - Filtered by zone or point
   - Returns all active weather advisories

### API Error Handling

- Network connectivity errors
- API rate limiting (429 status codes)
- Service unavailable (5xx status codes)
- Invalid location responses (404 status codes)
- Malformed data responses

## Error Handling

### Input Validation

- Zip code format validation (5-digit or 5+4 format)
- Command-line argument validation
- Configuration file validation

### Network Error Handling

- Connection timeouts (30-second maximum)
- DNS resolution failures
- HTTP error status codes
- JSON parsing errors
- API rate limiting with exponential backoff

### Data Processing Errors

- Missing or malformed weather data
- Invalid coordinate responses
- Empty advisory responses
- Timezone conversion errors

### User-Friendly Error Messages

- "Unable to connect to weather service"
- "Invalid zip code format. Please use 12345 or 12345-6789"
- "Weather data unavailable for zip code {zip_code}"
- "Service temporarily unavailable. Please try again later"

## Testing Strategy

### Unit Tests

- Input validation functions
- Data model serialization/deserialization
- API response parsing
- Error handling scenarios
- Output formatting functions

### Integration Tests

- End-to-end weather data retrieval
- API error response handling
- Cross-platform compatibility tests
- Network timeout scenarios

### Manual Testing

- Test on macOS, Windows, and Linux
- Test with various zip codes
- Test during different weather conditions
- Test with network connectivity issues
- Test command-line argument variations

## Cross-Platform Considerations

### Python Installation

- Target Python 3.7+ for broad compatibility
- Use only standard library modules where possible
- Minimize external dependencies

### File System

- Use `pathlib` for cross-platform path handling
- Store configuration in user home directory
- Handle different line endings appropriately

### Network Configuration

- Use `urllib` from standard library for HTTP requests
- Handle proxy configurations automatically
- Support both IPv4 and IPv6 connections

### Terminal Output

- Use ANSI color codes with fallback for unsupported terminals
- Handle different terminal encodings (UTF-8, ASCII)
- Respect terminal width for formatting

## Configuration

### Default Configuration

- Default zip code stored in `~/.weather-cli-config.json`
- API timeout settings
- Output format preferences (Fahrenheit/Celsius)

### Command-Line Interface

```bash
python weather.py [ZIP_CODE]
python weather.py --help
python weather.py --config  # Set default zip code
```

## Performance Considerations

- Concurrent API calls where possible (weather + alerts)
- Response caching for repeated requests within short timeframes
- Minimal memory footprint using streaming JSON parsing
- Fast startup time by avoiding heavy imports
