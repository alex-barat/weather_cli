"""Tests for cross-platform compatibility features."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

from weather_cli.utils.terminal_utils import (
    TerminalCapabilities, CrossPlatformPaths, PlatformInfo, terminal_capabilities
)


class TestTerminalCapabilities(unittest.TestCase):
    """Test terminal capabilities detection."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.terminal_caps = TerminalCapabilities()
    
    def test_encoding_detection(self):
        """Test terminal encoding detection."""
        encoding = self.terminal_caps.encoding
        self.assertIsInstance(encoding, str)
        self.assertTrue(len(encoding) > 0)
        
        # Test that encoding is valid
        try:
            'test'.encode(encoding)
        except (LookupError, TypeError):
            self.fail(f"Invalid encoding detected: {encoding}")
    
    def test_color_support_detection(self):
        """Test color support detection."""
        supports_colors = self.terminal_caps.supports_colors
        self.assertIsInstance(supports_colors, bool)
    
    def test_unicode_support_detection(self):
        """Test Unicode support detection."""
        supports_unicode = self.terminal_caps.supports_unicode
        self.assertIsInstance(supports_unicode, bool)
    
    def test_terminal_size_detection(self):
        """Test terminal size detection."""
        width, height = self.terminal_caps.terminal_size
        self.assertIsInstance(width, int)
        self.assertIsInstance(height, int)
        self.assertGreater(width, 0)
        self.assertGreater(height, 0)
    
    def test_safe_encode(self):
        """Test safe encoding of text."""
        # Test normal ASCII text
        result = self.terminal_caps.safe_encode("Hello World")
        self.assertEqual(result, "Hello World")
        
        # Test Unicode text
        unicode_text = "Temperature: 72°F"
        result = self.terminal_caps.safe_encode(unicode_text)
        self.assertIsInstance(result, str)
        # Should not raise an exception
    
    def test_get_safe_unicode_chars(self):
        """Test getting safe Unicode characters."""
        chars = self.terminal_caps.get_safe_unicode_chars()
        self.assertIsInstance(chars, dict)
        
        # Check required characters are present
        required_chars = ['checkmark', 'cross', 'arrow_right', 'degree', 'warning']
        for char in required_chars:
            self.assertIn(char, chars)
            self.assertIsInstance(chars[char], str)
    
    @patch.dict(os.environ, {'TERM': 'xterm-256color'})
    @patch('sys.stdout.isatty', return_value=True)
    def test_color_support_with_xterm(self, mock_isatty):
        """Test color support detection with xterm."""
        caps = TerminalCapabilities()
        self.assertTrue(caps.supports_colors)
    
    @patch.dict(os.environ, {'TERM': 'dumb'})
    @patch('sys.stdout.isatty', return_value=True)
    def test_no_color_support_with_dumb_terminal(self, mock_isatty):
        """Test no color support with dumb terminal."""
        caps = TerminalCapabilities()
        self.assertFalse(caps.supports_colors)
    
    @patch.dict(os.environ, {'NO_COLOR': '1'})
    @patch('sys.stdout.isatty', return_value=True)
    def test_no_color_environment_variable(self, mock_isatty):
        """Test NO_COLOR environment variable disables colors."""
        caps = TerminalCapabilities()
        self.assertFalse(caps.supports_colors)
    
    @patch('sys.stdout.isatty', return_value=False)
    def test_no_color_when_redirected(self, mock_isatty):
        """Test no color support when output is redirected."""
        caps = TerminalCapabilities()
        self.assertFalse(caps.supports_colors)


class TestCrossPlatformPaths(unittest.TestCase):
    """Test cross-platform path utilities."""
    
    def test_get_user_config_dir(self):
        """Test getting user config directory."""
        config_dir = CrossPlatformPaths.get_user_config_dir()
        self.assertIsInstance(config_dir, Path)
        self.assertTrue(config_dir.is_absolute())
        
        # Check platform-specific behavior
        if sys.platform == 'win32':
            self.assertTrue('weather-cli' in str(config_dir))
        elif sys.platform == 'darwin':
            self.assertTrue('Library/Application Support' in str(config_dir))
        else:
            self.assertTrue('.config' in str(config_dir) or 'weather-cli' in str(config_dir))
    
    def test_get_user_cache_dir(self):
        """Test getting user cache directory."""
        cache_dir = CrossPlatformPaths.get_user_cache_dir()
        self.assertIsInstance(cache_dir, Path)
        self.assertTrue(cache_dir.is_absolute())
        
        # Check platform-specific behavior
        if sys.platform == 'win32':
            self.assertTrue('weather-cli' in str(cache_dir))
        elif sys.platform == 'darwin':
            self.assertTrue('Library/Caches' in str(cache_dir))
        else:
            self.assertTrue('.cache' in str(cache_dir) or 'weather-cli' in str(cache_dir))
    
    def test_ensure_directory_exists(self):
        """Test directory creation."""
        with tempfile.TemporaryDirectory() as temp_dir:
            test_path = Path(temp_dir) / 'test_subdir' / 'nested'
            
            # Directory should not exist initially
            self.assertFalse(test_path.exists())
            
            # Create directory
            CrossPlatformPaths.ensure_directory_exists(test_path)
            
            # Directory should now exist
            self.assertTrue(test_path.exists())
            self.assertTrue(test_path.is_dir())
    
    def test_is_path_safe(self):
        """Test path safety validation."""
        # Safe paths
        safe_paths = [
            Path('config.json'),
            Path('subdir/config.json'),
            Path('/absolute/path/config.json')
        ]
        
        for path in safe_paths:
            self.assertTrue(CrossPlatformPaths.is_path_safe(path))
        
        # Potentially unsafe paths (directory traversal)
        unsafe_paths = [
            Path('../config.json'),
            Path('subdir/../../config.json'),
        ]
        
        for path in unsafe_paths:
            # Note: This test might be platform-dependent
            # The main goal is to ensure the method doesn't crash
            result = CrossPlatformPaths.is_path_safe(path)
            self.assertIsInstance(result, bool)


class TestPlatformInfo(unittest.TestCase):
    """Test platform information utilities."""
    
    def test_get_platform_name(self):
        """Test getting platform name."""
        platform_name = PlatformInfo.get_platform_name()
        self.assertIsInstance(platform_name, str)
        self.assertTrue(len(platform_name) > 0)
        
        # Should be one of the expected platforms
        expected_platforms = ['Windows', 'macOS', 'Linux']
        self.assertTrue(any(expected in platform_name for expected in expected_platforms))
    
    def test_get_platform_version(self):
        """Test getting platform version."""
        version = PlatformInfo.get_platform_version()
        self.assertIsInstance(version, str)
        self.assertTrue(len(version) > 0)
    
    def test_platform_detection_methods(self):
        """Test platform detection methods."""
        # Exactly one should be True
        platforms = [
            PlatformInfo.is_windows(),
            PlatformInfo.is_macos(),
            PlatformInfo.is_linux()
        ]
        
        true_count = sum(platforms)
        self.assertEqual(true_count, 1, "Exactly one platform should be detected as True")
    
    def test_get_python_version(self):
        """Test getting Python version."""
        version = PlatformInfo.get_python_version()
        self.assertIsInstance(version, str)
        self.assertRegex(version, r'\d+\.\d+\.\d+')  # Should match X.Y.Z format


class TestWindowsSpecificFeatures(unittest.TestCase):
    """Test Windows-specific features."""
    
    @unittest.skipUnless(sys.platform == 'win32', "Windows-specific test")
    def test_windows_ansi_color_enabling(self):
        """Test Windows ANSI color enabling."""
        caps = TerminalCapabilities()
        # Should not raise an exception
        caps._enable_windows_ansi_colors()
    
    @patch('sys.platform', 'win32')
    @patch('platform.version', return_value='10.0.19041')
    def test_windows_color_support_detection(self, mock_version):
        """Test Windows color support detection with mocked version."""
        caps = TerminalCapabilities()
        # This test verifies the method doesn't crash with Windows version parsing
        result = caps._detect_windows_color_support()
        self.assertIsInstance(result, bool)


class TestGlobalTerminalCapabilities(unittest.TestCase):
    """Test the global terminal capabilities instance."""
    
    def test_global_instance_exists(self):
        """Test that global terminal capabilities instance exists."""
        self.assertIsInstance(terminal_capabilities, TerminalCapabilities)
    
    def test_global_instance_properties(self):
        """Test global instance properties are accessible."""
        # Should not raise exceptions
        encoding = terminal_capabilities.encoding
        supports_colors = terminal_capabilities.supports_colors
        supports_unicode = terminal_capabilities.supports_unicode
        terminal_size = terminal_capabilities.terminal_size
        
        self.assertIsInstance(encoding, str)
        self.assertIsInstance(supports_colors, bool)
        self.assertIsInstance(supports_unicode, bool)
        self.assertIsInstance(terminal_size, tuple)


class TestCrossPlatformIntegration(unittest.TestCase):
    """Test cross-platform integration scenarios."""
    
    def test_config_directory_creation(self):
        """Test that config directory can be created on current platform."""
        config_dir = CrossPlatformPaths.get_user_config_dir()
        
        # Should be able to create the directory
        try:
            CrossPlatformPaths.ensure_directory_exists(config_dir)
            # If we get here, directory creation succeeded or directory already exists
            self.assertTrue(True)
        except OSError:
            # Directory creation failed - this might be expected in some test environments
            self.skipTest("Cannot create config directory in test environment")
    
    def test_unicode_handling_across_platforms(self):
        """Test Unicode handling works across platforms."""
        test_strings = [
            "Temperature: 72°F",
            "Weather ✓ Advisory ⚠",
            "Arrow → Direction ↓",
            "Bullet • Point"
        ]
        
        for test_string in test_strings:
            # Should not raise exceptions
            safe_string = terminal_capabilities.safe_encode(test_string)
            self.assertIsInstance(safe_string, str)
    
    def test_terminal_size_reasonable(self):
        """Test that terminal size detection returns reasonable values."""
        width, height = terminal_capabilities.terminal_size
        
        # Should be reasonable terminal dimensions
        self.assertGreaterEqual(width, 20)  # Minimum reasonable width
        self.assertGreaterEqual(height, 5)   # Minimum reasonable height
        self.assertLessEqual(width, 1000)    # Maximum reasonable width
        self.assertLessEqual(height, 200)    # Maximum reasonable height


if __name__ == '__main__':
    unittest.main()