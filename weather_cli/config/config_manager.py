"""Configuration management for weather CLI script."""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from weather_cli.utils.terminal_utils import CrossPlatformPaths


@dataclass
class WeatherConfig:
    """Configuration data class for weather CLI."""
    default_zip_code: Optional[str] = None
    api_timeout: int = 30
    temperature_unit: str = "fahrenheit"  # "fahrenheit" or "celsius"
    
    def validate(self) -> None:
        """Validate configuration values."""
        if self.default_zip_code is not None:
            # Import here to avoid circular imports
            from weather_cli.utils.input_validation import ZipCodeValidator
            if not ZipCodeValidator.is_valid_zip_code(self.default_zip_code):
                raise ValueError(f"Invalid default zip code format: {self.default_zip_code}")
        
        if self.api_timeout <= 0:
            raise ValueError("API timeout must be positive")
        
        if self.temperature_unit not in ["fahrenheit", "celsius"]:
            raise ValueError("Temperature unit must be 'fahrenheit' or 'celsius'")


class ConfigManager:
    """Manages configuration file operations with cross-platform support."""
    
    CONFIG_FILENAME = ".weather-cli-config.json"
    
    def __init__(self):
        """Initialize configuration manager with cross-platform path resolution."""
        self._config_path = self._get_config_path()
        self._config: Optional[WeatherConfig] = None
    
    def _get_config_path(self) -> Path:
        """Get cross-platform configuration file path."""
        # Use platform-appropriate config directory
        config_dir = CrossPlatformPaths.get_user_config_dir()
        CrossPlatformPaths.ensure_directory_exists(config_dir)
        return config_dir / self.CONFIG_FILENAME
    
    def load_config(self) -> WeatherConfig:
        """Load configuration from file or return default config."""
        if self._config is not None:
            return self._config
        
        try:
            if self._config_path.exists():
                with open(self._config_path, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                
                # Validate that config_data is a dictionary
                if not isinstance(config_data, dict):
                    raise ValueError("Configuration file must contain a JSON object")
                
                # Create config object from loaded data
                self._config = WeatherConfig(**config_data)
                self._config.validate()
            else:
                # Create default configuration
                self._config = WeatherConfig()
        
        except (json.JSONDecodeError, ValueError, TypeError) as e:
            raise ConfigurationError(f"Invalid configuration file: {e}")
        except (OSError, IOError) as e:
            raise ConfigurationError(f"Error reading configuration file: {e}")
        
        return self._config
    
    def save_config(self, config: WeatherConfig) -> None:
        """Save configuration to file."""
        try:
            # Validate configuration before saving
            config.validate()
            
            # Ensure parent directory exists
            self._config_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write configuration to file
            with open(self._config_path, 'w', encoding='utf-8') as f:
                json.dump(asdict(config), f, indent=2)
            
            # Update cached config
            self._config = config
        
        except (OSError, IOError) as e:
            raise ConfigurationError(f"Error writing configuration file: {e}")
        except ValueError as e:
            raise ConfigurationError(f"Invalid configuration: {e}")
    
    def update_default_zip_code(self, zip_code: str) -> None:
        """Update the default zip code in configuration."""
        config = self.load_config()
        config.default_zip_code = zip_code
        self.save_config(config)
    
    def get_default_zip_code(self) -> Optional[str]:
        """Get the default zip code from configuration."""
        config = self.load_config()
        return config.default_zip_code
    
    def get_api_timeout(self) -> int:
        """Get the API timeout setting."""
        config = self.load_config()
        return config.api_timeout
    
    def get_temperature_unit(self) -> str:
        """Get the temperature unit preference."""
        config = self.load_config()
        return config.temperature_unit
    
    def config_exists(self) -> bool:
        """Check if configuration file exists."""
        return self._config_path.exists()
    
    def get_config_path(self) -> Path:
        """Get the configuration file path."""
        return self._config_path
    
    def reset_config(self) -> None:
        """Reset configuration to defaults."""
        self._config = WeatherConfig()
        if self._config_path.exists():
            try:
                self._config_path.unlink()
            except (OSError, IOError) as e:
                raise ConfigurationError(f"Error removing configuration file: {e}")


class ConfigurationError(Exception):
    """Exception raised for configuration-related errors."""
    pass