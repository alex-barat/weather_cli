"""Unit tests for configuration management."""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, mock_open

from weather_cli.config.config_manager import (
    WeatherConfig, 
    ConfigManager, 
    ConfigurationError
)


class TestWeatherConfig(unittest.TestCase):
    """Test cases for WeatherConfig data class."""
    
    def test_default_config_creation(self):
        """Test creating default configuration."""
        config = WeatherConfig()
        self.assertIsNone(config.default_zip_code)
        self.assertEqual(config.api_timeout, 30)
        self.assertEqual(config.temperature_unit, "fahrenheit")
    
    def test_custom_config_creation(self):
        """Test creating configuration with custom values."""
        config = WeatherConfig(
            default_zip_code="12345",
            api_timeout=60,
            temperature_unit="celsius"
        )
        self.assertEqual(config.default_zip_code, "12345")
        self.assertEqual(config.api_timeout, 60)
        self.assertEqual(config.temperature_unit, "celsius")
    
    def test_validate_valid_config(self):
        """Test validation of valid configuration."""
        config = WeatherConfig(
            default_zip_code="12345",
            api_timeout=30,
            temperature_unit="fahrenheit"
        )
        # Should not raise any exception
        config.validate()
    
    def test_validate_invalid_zip_code(self):
        """Test validation with invalid zip code."""
        config = WeatherConfig(default_zip_code="invalid")
        with self.assertRaises(ValueError) as context:
            config.validate()
        self.assertIn("Invalid default zip code format", str(context.exception))
    
    def test_validate_invalid_timeout(self):
        """Test validation with invalid timeout."""
        config = WeatherConfig(api_timeout=0)
        with self.assertRaises(ValueError) as context:
            config.validate()
        self.assertIn("API timeout must be positive", str(context.exception))
    
    def test_validate_invalid_temperature_unit(self):
        """Test validation with invalid temperature unit."""
        config = WeatherConfig(temperature_unit="kelvin")
        with self.assertRaises(ValueError) as context:
            config.validate()
        self.assertIn("Temperature unit must be", str(context.exception))


class TestConfigManager(unittest.TestCase):
    """Test cases for ConfigManager class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        # Create the weather-cli subdirectory to match the new structure
        self.config_dir = Path(self.temp_dir) / "weather-cli"
        self.config_dir.mkdir(exist_ok=True)
        self.config_path = self.config_dir / ".weather-cli-config.json"
    
    def tearDown(self):
        """Clean up test fixtures."""
        # Use shutil.rmtree to handle nested directories
        if Path(self.temp_dir).exists():
            shutil.rmtree(self.temp_dir)
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_get_config_path(self, mock_get_config_dir, mock_ensure_dir):
        """Test cross-platform config path resolution."""
        mock_get_config_dir.return_value = self.config_dir
        manager = ConfigManager()
        expected_path = self.config_dir / ".weather-cli-config.json"
        self.assertEqual(manager.get_config_path(), expected_path)
        mock_ensure_dir.assert_called_once_with(self.config_dir)
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_load_default_config(self, mock_get_config_dir, mock_ensure_dir):
        """Test loading default configuration when no file exists."""
        mock_get_config_dir.return_value = self.config_dir
        manager = ConfigManager()
        config = manager.load_config()
        
        self.assertIsInstance(config, WeatherConfig)
        self.assertIsNone(config.default_zip_code)
        self.assertEqual(config.api_timeout, 30)
        self.assertEqual(config.temperature_unit, "fahrenheit")
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_load_existing_config(self, mock_get_config_dir, mock_ensure_dir):
        """Test loading configuration from existing file."""
        mock_get_config_dir.return_value = self.config_dir
        
        # Create test config file
        config_data = {
            "default_zip_code": "12345",
            "api_timeout": 60,
            "temperature_unit": "celsius"
        }
        with open(self.config_path, 'w') as f:
            json.dump(config_data, f)
        
        manager = ConfigManager()
        config = manager.load_config()
        
        self.assertEqual(config.default_zip_code, "12345")
        self.assertEqual(config.api_timeout, 60)
        self.assertEqual(config.temperature_unit, "celsius")
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_load_invalid_json_config(self, mock_get_config_dir, mock_ensure_dir):
        """Test loading configuration with invalid JSON."""
        mock_get_config_dir.return_value = self.config_dir
        
        # Create invalid JSON file
        with open(self.config_path, 'w') as f:
            f.write("invalid json content")
        
        manager = ConfigManager()
        with self.assertRaises(ConfigurationError) as context:
            manager.load_config()
        self.assertIn("Invalid configuration file", str(context.exception))
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_load_invalid_config_data(self, mock_get_config_dir, mock_ensure_dir):
        """Test loading configuration with invalid data."""
        mock_get_config_dir.return_value = self.config_dir
        
        # Create config with invalid zip code
        config_data = {
            "default_zip_code": "invalid",
            "api_timeout": 30,
            "temperature_unit": "fahrenheit"
        }
        with open(self.config_path, 'w') as f:
            json.dump(config_data, f)
        
        manager = ConfigManager()
        with self.assertRaises(ConfigurationError) as context:
            manager.load_config()
        self.assertIn("Invalid configuration file", str(context.exception))
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_save_config(self, mock_get_config_dir, mock_ensure_dir):
        """Test saving configuration to file."""
        mock_get_config_dir.return_value = self.config_dir
        
        manager = ConfigManager()
        config = WeatherConfig(
            default_zip_code="12345",
            api_timeout=45,
            temperature_unit="celsius"
        )
        
        manager.save_config(config)
        
        # Verify file was created and contains correct data
        self.assertTrue(self.config_path.exists())
        with open(self.config_path, 'r') as f:
            saved_data = json.load(f)
        
        self.assertEqual(saved_data["default_zip_code"], "12345")
        self.assertEqual(saved_data["api_timeout"], 45)
        self.assertEqual(saved_data["temperature_unit"], "celsius")
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_save_invalid_config(self, mock_get_config_dir, mock_ensure_dir):
        """Test saving invalid configuration."""
        mock_get_config_dir.return_value = self.config_dir
        
        manager = ConfigManager()
        config = WeatherConfig(default_zip_code="invalid")
        
        with self.assertRaises(ConfigurationError) as context:
            manager.save_config(config)
        self.assertIn("Invalid configuration", str(context.exception))
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_update_default_zip_code(self, mock_get_config_dir, mock_ensure_dir):
        """Test updating default zip code."""
        mock_get_config_dir.return_value = self.config_dir
        
        manager = ConfigManager()
        manager.update_default_zip_code("54321")
        
        # Verify the zip code was updated
        config = manager.load_config()
        self.assertEqual(config.default_zip_code, "54321")
        
        # Verify it was saved to file
        self.assertTrue(self.config_path.exists())
        with open(self.config_path, 'r') as f:
            saved_data = json.load(f)
        self.assertEqual(saved_data["default_zip_code"], "54321")
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_get_default_zip_code(self, mock_get_config_dir, mock_ensure_dir):
        """Test getting default zip code."""
        mock_get_config_dir.return_value = self.config_dir
        
        # Create config with zip code
        config_data = {"default_zip_code": "98765"}
        with open(self.config_path, 'w') as f:
            json.dump(config_data, f)
        
        manager = ConfigManager()
        zip_code = manager.get_default_zip_code()
        self.assertEqual(zip_code, "98765")
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_get_api_timeout(self, mock_get_config_dir, mock_ensure_dir):
        """Test getting API timeout setting."""
        mock_get_config_dir.return_value = self.config_dir
        
        manager = ConfigManager()
        timeout = manager.get_api_timeout()
        self.assertEqual(timeout, 30)  # Default value
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_get_temperature_unit(self, mock_get_config_dir, mock_ensure_dir):
        """Test getting temperature unit preference."""
        mock_get_config_dir.return_value = self.config_dir
        
        manager = ConfigManager()
        unit = manager.get_temperature_unit()
        self.assertEqual(unit, "fahrenheit")  # Default value
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_config_exists(self, mock_get_config_dir, mock_ensure_dir):
        """Test checking if configuration file exists."""
        mock_get_config_dir.return_value = self.config_dir
        
        manager = ConfigManager()
        
        # Initially should not exist
        self.assertFalse(manager.config_exists())
        
        # Create config file
        with open(self.config_path, 'w') as f:
            json.dump({}, f)
        
        # Now should exist
        self.assertTrue(manager.config_exists())
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_reset_config(self, mock_get_config_dir, mock_ensure_dir):
        """Test resetting configuration to defaults."""
        mock_get_config_dir.return_value = self.config_dir
        
        # Create config file with custom values
        config_data = {"default_zip_code": "12345"}
        with open(self.config_path, 'w') as f:
            json.dump(config_data, f)
        
        manager = ConfigManager()
        
        # Load and verify custom config
        config = manager.load_config()
        self.assertEqual(config.default_zip_code, "12345")
        
        # Reset config
        manager.reset_config()
        
        # Verify file was removed and config is default
        self.assertFalse(self.config_path.exists())
        config = manager.load_config()
        self.assertIsNone(config.default_zip_code)
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_config_caching(self, mock_get_config_dir, mock_ensure_dir):
        """Test that configuration is cached after first load."""
        mock_get_config_dir.return_value = self.config_dir
        
        # Create config file
        config_data = {"default_zip_code": "12345"}
        with open(self.config_path, 'w') as f:
            json.dump(config_data, f)
        
        manager = ConfigManager()
        
        # Load config twice
        config1 = manager.load_config()
        config2 = manager.load_config()
        
        # Should be the same object (cached)
        self.assertIs(config1, config2)
    
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.ensure_directory_exists')
    @patch('weather_cli.utils.terminal_utils.CrossPlatformPaths.get_user_config_dir')
    def test_non_dict_config_file(self, mock_get_config_dir, mock_ensure_dir):
        """Test handling of config file that doesn't contain a JSON object."""
        mock_get_config_dir.return_value = self.config_dir
        
        # Create config file with array instead of object
        with open(self.config_path, 'w') as f:
            json.dump(["not", "an", "object"], f)
        
        manager = ConfigManager()
        with self.assertRaises(ConfigurationError) as context:
            manager.load_config()
        self.assertIn("Configuration file must contain a JSON object", str(context.exception))


if __name__ == '__main__':
    unittest.main()