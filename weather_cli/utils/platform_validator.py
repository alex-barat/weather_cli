"""Platform validation utilities for testing cross-platform compatibility."""

import os
import sys
import tempfile
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from weather_cli.utils.terminal_utils import (
    TerminalCapabilities, CrossPlatformPaths, PlatformInfo, terminal_capabilities
)


class PlatformValidator:
    """Validates cross-platform compatibility features."""
    
    def __init__(self):
        """Initialize platform validator."""
        self.platform_info = PlatformInfo()
        self.terminal_caps = terminal_capabilities
        self.validation_results = {}
    
    def validate_all(self) -> Dict[str, bool]:
        """
        Run all platform validation tests.
        
        Returns:
            Dictionary of validation results
        """
        validations = [
            ('terminal_encoding', self.validate_terminal_encoding),
            ('color_support', self.validate_color_support),
            ('unicode_support', self.validate_unicode_support),
            ('path_operations', self.validate_path_operations),
            ('file_operations', self.validate_file_operations),
            ('terminal_size', self.validate_terminal_size),
            ('platform_detection', self.validate_platform_detection),
        ]
        
        results = {}
        for name, validator in validations:
            try:
                results[name] = validator()
            except Exception as e:
                print(f"Validation '{name}' failed with error: {e}")
                results[name] = False
        
        self.validation_results = results
        return results
    
    def validate_terminal_encoding(self) -> bool:
        """Validate terminal encoding detection and handling."""
        try:
            # Test encoding detection
            encoding = self.terminal_caps.encoding
            if not encoding or not isinstance(encoding, str):
                return False
            
            # Test encoding validity
            test_text = "Hello World"
            test_text.encode(encoding)
            
            # Test safe encoding with Unicode
            unicode_text = "Temperature: 72°F ✓"
            safe_text = self.terminal_caps.safe_encode(unicode_text)
            if not isinstance(safe_text, str):
                return False
            
            return True
        except Exception:
            return False
    
    def validate_color_support(self) -> bool:
        """Validate color support detection."""
        try:
            # Test color support detection
            supports_colors = self.terminal_caps.supports_colors
            if not isinstance(supports_colors, bool):
                return False
            
            # Test that color detection is consistent
            # (calling it multiple times should return the same result)
            for _ in range(3):
                if self.terminal_caps.supports_colors != supports_colors:
                    return False
            
            return True
        except Exception:
            return False
    
    def validate_unicode_support(self) -> bool:
        """Validate Unicode support detection and character handling."""
        try:
            # Test Unicode support detection
            supports_unicode = self.terminal_caps.supports_unicode
            if not isinstance(supports_unicode, bool):
                return False
            
            # Test safe Unicode character retrieval
            chars = self.terminal_caps.get_safe_unicode_chars()
            if not isinstance(chars, dict):
                return False
            
            # Test required characters are present
            required_chars = ['checkmark', 'cross', 'degree', 'warning']
            for char in required_chars:
                if char not in chars or not isinstance(chars[char], str):
                    return False
            
            return True
        except Exception:
            return False
    
    def validate_path_operations(self) -> bool:
        """Validate cross-platform path operations."""
        try:
            # Test config directory path
            config_dir = CrossPlatformPaths.get_user_config_dir()
            if not isinstance(config_dir, Path) or not config_dir.is_absolute():
                return False
            
            # Test cache directory path
            cache_dir = CrossPlatformPaths.get_user_cache_dir()
            if not isinstance(cache_dir, Path) or not cache_dir.is_absolute():
                return False
            
            # Test path safety validation
            safe_path = Path('config.json')
            if not CrossPlatformPaths.is_path_safe(safe_path):
                return False
            
            return True
        except Exception:
            return False
    
    def validate_file_operations(self) -> bool:
        """Validate cross-platform file operations."""
        try:
            with tempfile.TemporaryDirectory() as temp_dir:
                test_dir = Path(temp_dir) / 'test_subdir'
                
                # Test directory creation
                CrossPlatformPaths.ensure_directory_exists(test_dir)
                if not test_dir.exists() or not test_dir.is_dir():
                    return False
                
                # Test file creation and writing
                test_file = test_dir / 'test_config.json'
                test_content = '{"test": "value", "unicode": "°F"}'
                
                with open(test_file, 'w', encoding='utf-8') as f:
                    f.write(test_content)
                
                # Test file reading
                with open(test_file, 'r', encoding='utf-8') as f:
                    read_content = f.read()
                
                if read_content != test_content:
                    return False
                
                return True
        except Exception:
            return False
    
    def validate_terminal_size(self) -> bool:
        """Validate terminal size detection."""
        try:
            width, height = self.terminal_caps.terminal_size
            
            # Check types
            if not isinstance(width, int) or not isinstance(height, int):
                return False
            
            # Check reasonable bounds
            if width < 10 or height < 5 or width > 1000 or height > 200:
                return False
            
            return True
        except Exception:
            return False
    
    def validate_platform_detection(self) -> bool:
        """Validate platform detection."""
        try:
            # Test platform name
            platform_name = self.platform_info.get_platform_name()
            if not isinstance(platform_name, str) or len(platform_name) == 0:
                return False
            
            # Test platform version
            platform_version = self.platform_info.get_platform_version()
            if not isinstance(platform_version, str) or len(platform_version) == 0:
                return False
            
            # Test Python version
            python_version = self.platform_info.get_python_version()
            if not isinstance(python_version, str) or '.' not in python_version:
                return False
            
            # Test platform detection methods
            platform_checks = [
                self.platform_info.is_windows(),
                self.platform_info.is_macos(),
                self.platform_info.is_linux()
            ]
            
            # Exactly one should be True
            if sum(platform_checks) != 1:
                return False
            
            return True
        except Exception:
            return False
    
    def generate_platform_report(self) -> str:
        """
        Generate a comprehensive platform compatibility report.
        
        Returns:
            Formatted report string
        """
        if not self.validation_results:
            self.validate_all()
        
        lines = []
        lines.append("=" * 60)
        lines.append("WEATHER CLI CROSS-PLATFORM COMPATIBILITY REPORT")
        lines.append("=" * 60)
        lines.append("")
        
        # Platform information
        lines.append("Platform Information:")
        lines.append(f"  Platform: {self.platform_info.get_platform_name()}")
        lines.append(f"  Version: {self.platform_info.get_platform_version()}")
        lines.append(f"  Python: {self.platform_info.get_python_version()}")
        lines.append("")
        
        # Terminal capabilities
        lines.append("Terminal Capabilities:")
        lines.append(f"  Encoding: {self.terminal_caps.encoding}")
        lines.append(f"  Color Support: {self.terminal_caps.supports_colors}")
        lines.append(f"  Unicode Support: {self.terminal_caps.supports_unicode}")
        width, height = self.terminal_caps.terminal_size
        lines.append(f"  Terminal Size: {width}x{height}")
        lines.append("")
        
        # Path information
        lines.append("Path Configuration:")
        lines.append(f"  Config Dir: {CrossPlatformPaths.get_user_config_dir()}")
        lines.append(f"  Cache Dir: {CrossPlatformPaths.get_user_cache_dir()}")
        lines.append("")
        
        # Validation results
        lines.append("Validation Results:")
        for test_name, result in self.validation_results.items():
            status = "✓ PASS" if result else "✗ FAIL"
            lines.append(f"  {test_name}: {status}")
        
        lines.append("")
        
        # Overall status
        all_passed = all(self.validation_results.values())
        overall_status = "✓ ALL TESTS PASSED" if all_passed else "✗ SOME TESTS FAILED"
        lines.append(f"Overall Status: {overall_status}")
        lines.append("=" * 60)
        
        return "\n".join(lines)
    
    def get_compatibility_issues(self) -> List[str]:
        """
        Get list of compatibility issues found.
        
        Returns:
            List of issue descriptions
        """
        if not self.validation_results:
            self.validate_all()
        
        issues = []
        
        for test_name, result in self.validation_results.items():
            if not result:
                issue_descriptions = {
                    'terminal_encoding': 'Terminal encoding detection or handling failed',
                    'color_support': 'Color support detection failed',
                    'unicode_support': 'Unicode support detection or character handling failed',
                    'path_operations': 'Cross-platform path operations failed',
                    'file_operations': 'File system operations failed',
                    'terminal_size': 'Terminal size detection failed',
                    'platform_detection': 'Platform detection failed',
                }
                
                description = issue_descriptions.get(test_name, f'Unknown issue with {test_name}')
                issues.append(description)
        
        return issues


def run_platform_validation() -> None:
    """Run platform validation and print results."""
    validator = PlatformValidator()
    report = validator.generate_platform_report()
    print(report)
    
    issues = validator.get_compatibility_issues()
    if issues:
        print("\nCompatibility Issues Found:")
        for i, issue in enumerate(issues, 1):
            print(f"  {i}. {issue}")
        sys.exit(1)
    else:
        print("\n✓ All compatibility tests passed!")
        sys.exit(0)


if __name__ == '__main__':
    run_platform_validation()