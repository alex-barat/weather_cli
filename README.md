# Weather CLI 🌤️

A cross-platform command-line weather application that provides current weather conditions and active weather advisories for any US zip code.

## Features ✨

- 🌡️ **Current Weather Data**: Temperature (Celsius), precipitation probability, and conditions
- 🚨 **Weather Advisories**: Active weather alerts and warnings from the National Weather Service
- 🌍 **Cross-Platform**: Works on Windows, macOS, and Linux
- ⚡ **Fast Performance**: Concurrent API calls complete requests in under 10 seconds
- 🎨 **Colorized Output**: Beautiful terminal display with color-coded information
- 🔧 **Configuration**: Set default zip codes for quick access
- 📍 **Flexible Input**: Supports both 5-digit (12345) and 5+4 (12345-6789) zip code formats
- 🛡️ **Robust Error Handling**: Graceful handling of network issues and partial data

## Quick Start 🚀

### Basic Usage

```bash
# Get weather for a specific zip code
python weather.py 90210

# Get weather for New York City
python weather.py 10001

# Get weather with extended zip code
python weather.py 90210-1234
```

### Example Output

```
Getting weather for 90210... ✓
Weather for Beverly Hills, CA
Temperature: 20°C
Chance of rain: 0%
Conditions: Mostly Clear

Active Weather Advisories for 90210

Moderate (1)
  • Heat Advisory (Moderate)
    Time: 09/24 02:00 PM - 09/24 08:00 PM
    Hot temperatures and high humidity expected
    Details: https://forecast.weather.gov/showsigwx.php?warnzone=CAZ547
```

## Installation 📦

### Prerequisites

- Python 3.7 or higher
- Internet connection

### Setup

1. **Clone or download the project**

   ```bash
   git clone <repository-url>
   cd weather-cli-script
   ```

2. **No additional dependencies required!**
   The project uses only Python standard library modules.

3. **Make the script executable (optional)**
   ```bash
   chmod +x weather.py
   ```

## Usage Guide 📖

### Command Line Options

```bash
# Basic weather lookup
python weather.py <zip_code>

# Configuration mode
python weather.py --config

# Help information
python weather.py --help

# Version information
python weather.py --version
```

### Configuration

Set a default zip code to avoid typing it every time:

```bash
python weather.py --config
```

This will prompt you to enter a default zip code. Once set, you can simply run:

```bash
python weather.py
```

### Supported Zip Code Formats

- **5-digit**: `12345`
- **5+4 format**: `12345-6789`
- **With whitespace**: `" 12345 "` (automatically cleaned)

### Example Zip Codes to Try

| Zip Code | Location          | Description        |
| -------- | ----------------- | ------------------ |
| `10001`  | New York City, NY | Urban weather      |
| `90210`  | Beverly Hills, CA | West Coast weather |
| `60601`  | Chicago, IL       | Midwest weather    |
| `33101`  | Miami, FL         | Tropical weather   |
| `02101`  | Boston, MA        | East Coast weather |
| `98101`  | Seattle, WA       | Pacific Northwest  |
| `80202`  | Denver, CO        | Mountain weather   |
| `75201`  | Dallas, TX        | Southern weather   |

## Creating a Shell Shortcut 🔗

### For macOS/Linux (Bash/Zsh)

1. **Create an alias in your shell profile**:

   ```bash
   # Add to ~/.bashrc, ~/.zshrc, or ~/.profile
   echo 'alias weather="python3 /full/path/to/weather.py"' >> ~/.zshrc

   # Reload your shell configuration
   source ~/.zshrc
   ```

2. **Or create a symbolic link**:

   ```bash
   # Make the script executable
   chmod +x weather.py

   # Create a symlink in your PATH
   sudo ln -s /full/path/to/weather.py /usr/local/bin/weather
   ```

3. **Or create a wrapper script**:

   ```bash
   # Create a wrapper script
   sudo nano /usr/local/bin/weather

   # Add this content:
   #!/bin/bash
   python3 /full/path/to/weather.py "$@"

   # Make it executable
   sudo chmod +x /usr/local/bin/weather
   ```

### For Windows

1. **Create a batch file**:

   Create `weather.bat` in a directory that's in your PATH:

   ```batch
   @echo off
   python "C:\full\path\to\weather.py" %*
   ```

2. **Or add to PATH**:

   Add the directory containing `weather.py` to your Windows PATH environment variable.

### Usage After Setup

Once configured, you can use the shortcut:

```bash
weather 90210           # Get weather for Beverly Hills
weather 10001           # Get weather for NYC
weather --config        # Configure default zip code
weather                 # Use default zip code
```

## Testing 🧪

### Run the Test Suite

The project includes a comprehensive test suite:

```bash
# Run all tests
python -m unittest discover tests -v

# Run specific test categories
python -m unittest tests.test_integration_end_to_end -v
python -m unittest tests.test_mock_api_responses -v
python -m unittest tests.test_zip_code_edge_cases -v
python -m unittest tests.test_performance_timeouts -v
```

### Debug Tools

Use the included debug scripts to troubleshoot issues:

```bash
# Debug location resolution
python debug_location.py 90210

# Debug full weather retrieval process
python debug_weather.py 90210
```

### Test Invalid Inputs

Try these to see error handling in action:

```bash
python weather.py 1234        # Too short
python weather.py abcde       # Invalid characters
python weather.py 12345-abc   # Invalid +4 format
```

## Architecture 🏗️

### Project Structure

```
weather-cli-script/
├── weather.py                 # Main entry point
├── weather_cli/              # Core application modules
│   ├── models/               # Data models
│   ├── services/             # API services
│   ├── formatters/           # Output formatting
│   ├── utils/                # Utilities
│   └── config/               # Configuration management
├── tests/                    # Comprehensive test suite
├── debug_location.py         # Location debugging tool
├── debug_weather.py          # Weather debugging tool
└── README.md                 # This file
```

### Key Components

- **Location Service**: Converts zip codes to coordinates using Zippopotam.us API
- **Weather Service**: Retrieves current conditions from National Weather Service
- **Alert Service**: Fetches active weather advisories and warnings
- **Output Formatter**: Provides colorized, cross-platform terminal output
- **Error Handler**: Comprehensive error handling with user-friendly messages

### APIs Used

1. **Zippopotam.us**: Free zip code to coordinates conversion
2. **National Weather Service**: Official US weather data and alerts
   - Points API: Get forecast office and grid coordinates
   - Observations API: Current weather conditions
   - Alerts API: Active weather advisories

## Error Handling 🛡️

The application gracefully handles various error scenarios:

- **Network Issues**: Connection timeouts, DNS failures
- **Invalid Zip Codes**: Format validation with helpful error messages
- **API Failures**: Service unavailable, rate limiting, malformed responses
- **Partial Data**: Shows available data with warnings for missing information
- **Location Not Found**: Clear error messages for invalid zip codes

## Performance ⚡

- **Response Time**: Completes requests in under 10 seconds
- **Concurrent Processing**: Weather and advisory data retrieved simultaneously
- **Timeout Management**: 30-second maximum timeout with exponential backoff
- **Memory Efficient**: Minimal resource usage with proper cleanup

## Contributing 🤝

### Development Setup

1. Clone the repository
2. Run the test suite to ensure everything works
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass

### Code Style

- Follow PEP 8 Python style guidelines
- Add docstrings to all functions and classes
- Include type hints where appropriate
- Write comprehensive tests for new features

## Troubleshooting 🔧

### Common Issues

**"Zip code not found" errors**:

- Verify the zip code is valid and exists
- Try a different zip code to test connectivity
- Check internet connection

**Network connectivity issues**:

- Ensure internet connection is working
- Check if firewall is blocking the application
- Try again later if services are temporarily unavailable

**No weather data available**:

- Some locations may not have nearby weather stations
- Try a zip code for a larger city nearby
- Check if the National Weather Service is experiencing issues

### Debug Mode

Use the debug scripts for detailed troubleshooting:

```bash
# Check location resolution
python debug_location.py <zip_code>

# Check full weather retrieval process
python debug_weather.py <zip_code>
```

## License 📄

This project is open source. Feel free to use, modify, and distribute according to your needs.

## Support 💬

For issues, questions, or contributions, please refer to the project repository or documentation.

---

**Enjoy checking the weather from your terminal!** 🌈
