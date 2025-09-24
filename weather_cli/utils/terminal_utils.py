"""Cross-platform terminal utilities for weather CLI."""

import os
import sys
import locale
import platform
from typing import Optional, Tuple
from pathlib import Path


class TerminalCapabilities:
    """Detects and manages terminal capabilities across platforms."""
    
    def __init__(self):
        """Initialize terminal capabilities detection."""
        self._encoding = self._detect_encoding()
        self._supports_colors = self._detect_color_support()
        self._supports_unicode = self._detect_unicode_support()
        self._terminal_size = self._get_terminal_size()
    
    @property
    def encoding(self) -> str:
        """Get the terminal encoding."""
        return self._encoding
    
    @property
    def supports_colors(self) -> bool:
        """Check if terminal supports ANSI colors."""
        return self._supports_colors
    
    @property
    def supports_unicode(self) -> bool:
        """Check if terminal supports Unicode characters."""
        return self._supports_unicode
    
    @property
    def terminal_size(self) -> Tuple[int, int]:
        """Get terminal size as (width, height)."""
        return self._terminal_size
    
    def _detect_encoding(self) -> str:
        """
        Detect the appropriate encoding for terminal output.
        
        Returns:
            Encoding string (e.g., 'utf-8', 'cp1252', 'ascii')
        """
        # Try to get encoding from stdout
        if hasattr(sys.stdout, 'encoding') and sys.stdout.encoding:
            encoding = sys.stdout.encoding
        else:
            # Fallback to locale encoding
            try:
                encoding = locale.getpreferredencoding()
            except Exception:
                # Ultimate fallback
                encoding = 'utf-8' if sys.platform != 'win32' else 'cp1252'
        
        # Validate encoding
        try:
            'test'.encode(encoding)
            return encoding
        except (LookupError, TypeError):
            # If encoding is invalid, use safe fallback
            return 'utf-8' if sys.platform != 'win32' else 'cp1252'
    
    def _detect_color_support(self) -> bool:
        """
        Detect if the terminal supports ANSI color codes.
        
        Returns:
            True if colors are supported, False otherwise
        """
        # Check if output is being redirected
        if not sys.stdout.isatty():
            return False
        
        # Check environment variables that indicate color support
        if os.environ.get('NO_COLOR'):
            return False
        
        if os.environ.get('FORCE_COLOR') or os.environ.get('CLICOLOR_FORCE'):
            return True
        
        # Check TERM environment variable
        term = os.environ.get('TERM', '').lower()
        
        # Common terminals that support colors
        color_terms = [
            'xterm', 'xterm-color', 'xterm-256color',
            'screen', 'screen-256color',
            'tmux', 'tmux-256color',
            'rxvt', 'ansi', 'cygwin', 'linux',
            'vt100', 'vt220', 'vt320'
        ]
        
        if any(color_term in term for color_term in color_terms):
            return True
        
        # Platform-specific checks
        if sys.platform == 'win32':
            return self._detect_windows_color_support()
        elif sys.platform == 'darwin':
            # macOS Terminal.app and iTerm2 support colors
            return term != 'dumb'
        else:
            # Linux and other Unix-like systems
            return term not in ['dumb', '']
    
    def _detect_windows_color_support(self) -> bool:
        """
        Detect Windows terminal color support.
        
        Returns:
            True if Windows terminal supports ANSI colors
        """
        try:
            # Check Windows version
            version = platform.version()
            if '.' in version:
                # Windows 10 version 1607 (build 14393) and later support ANSI colors
                build = int(version.split('.')[-1])
                if build >= 14393:
                    # Enable ANSI color support on Windows
                    self._enable_windows_ansi_colors()
                    return True
        except (ValueError, AttributeError):
            pass
        
        # Check for Windows Terminal or other modern terminals
        if os.environ.get('WT_SESSION') or os.environ.get('TERM_PROGRAM'):
            return True
        
        return False
    
    def _enable_windows_ansi_colors(self) -> None:
        """Enable ANSI color support on Windows 10+."""
        try:
            import ctypes
            from ctypes import wintypes
            
            # Get handle to stdout
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
            
            # Get current console mode
            mode = wintypes.DWORD()
            kernel32.GetConsoleMode(handle, ctypes.byref(mode))
            
            # Enable ANSI escape sequence processing
            ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
            mode.value |= ENABLE_VIRTUAL_TERMINAL_PROCESSING
            
            # Set the new console mode
            kernel32.SetConsoleMode(handle, mode)
        except Exception:
            # If we can't enable ANSI colors, that's okay
            pass
    
    def _detect_unicode_support(self) -> bool:
        """
        Detect if terminal supports Unicode characters.
        
        Returns:
            True if Unicode is supported
        """
        # Check encoding
        encoding = self._encoding.lower()
        if 'utf' in encoding:
            return True
        
        # Test Unicode support by trying to encode a Unicode character
        try:
            '✓'.encode(self._encoding)
            return True
        except UnicodeEncodeError:
            return False
    
    def _get_terminal_size(self) -> Tuple[int, int]:
        """
        Get terminal size in characters.
        
        Returns:
            Tuple of (width, height)
        """
        try:
            # Try using shutil.get_terminal_size (Python 3.3+)
            import shutil
            size = shutil.get_terminal_size()
            return (size.columns, size.lines)
        except Exception:
            # Fallback to environment variables or defaults
            try:
                width = int(os.environ.get('COLUMNS', 80))
                height = int(os.environ.get('LINES', 24))
                return (width, height)
            except ValueError:
                return (80, 24)  # Default terminal size
    
    def safe_encode(self, text: str) -> str:
        """
        Safely encode text for terminal output.
        
        Args:
            text: Text to encode
            
        Returns:
            Safely encoded text
        """
        try:
            # Try to encode with the detected encoding
            text.encode(self._encoding)
            return text
        except UnicodeEncodeError:
            # Replace problematic characters
            return text.encode(self._encoding, errors='replace').decode(self._encoding)
    
    def get_safe_unicode_chars(self) -> dict:
        """
        Get safe Unicode characters based on terminal capabilities.
        
        Returns:
            Dictionary of Unicode characters or ASCII fallbacks
        """
        if self.supports_unicode:
            return {
                'checkmark': '✓',
                'cross': '✗',
                'arrow_right': '→',
                'arrow_down': '↓',
                'bullet': '•',
                'degree': '°',
                'warning': '⚠',
                'info': 'ℹ'
            }
        else:
            return {
                'checkmark': 'OK',
                'cross': 'X',
                'arrow_right': '->',
                'arrow_down': 'v',
                'bullet': '*',
                'degree': 'deg',
                'warning': '!',
                'info': 'i'
            }


class CrossPlatformPaths:
    """Cross-platform path utilities."""
    
    @staticmethod
    def get_user_config_dir() -> Path:
        """
        Get user configuration directory for the application.
        
        Returns:
            Path to user config directory
        """
        if sys.platform == 'win32':
            # Windows: Use APPDATA
            appdata = os.environ.get('APPDATA')
            if appdata:
                return Path(appdata) / 'weather-cli'
            else:
                return Path.home() / 'AppData' / 'Roaming' / 'weather-cli'
        elif sys.platform == 'darwin':
            # macOS: Use ~/Library/Application Support
            return Path.home() / 'Library' / 'Application Support' / 'weather-cli'
        else:
            # Linux/Unix: Use XDG_CONFIG_HOME or ~/.config
            config_home = os.environ.get('XDG_CONFIG_HOME')
            if config_home:
                return Path(config_home) / 'weather-cli'
            else:
                return Path.home() / '.config' / 'weather-cli'
    
    @staticmethod
    def get_user_cache_dir() -> Path:
        """
        Get user cache directory for the application.
        
        Returns:
            Path to user cache directory
        """
        if sys.platform == 'win32':
            # Windows: Use LOCALAPPDATA
            localappdata = os.environ.get('LOCALAPPDATA')
            if localappdata:
                return Path(localappdata) / 'weather-cli'
            else:
                return Path.home() / 'AppData' / 'Local' / 'weather-cli'
        elif sys.platform == 'darwin':
            # macOS: Use ~/Library/Caches
            return Path.home() / 'Library' / 'Caches' / 'weather-cli'
        else:
            # Linux/Unix: Use XDG_CACHE_HOME or ~/.cache
            cache_home = os.environ.get('XDG_CACHE_HOME')
            if cache_home:
                return Path(cache_home) / 'weather-cli'
            else:
                return Path.home() / '.cache' / 'weather-cli'
    
    @staticmethod
    def ensure_directory_exists(path: Path) -> None:
        """
        Ensure directory exists, creating it if necessary.
        
        Args:
            path: Directory path to create
            
        Raises:
            OSError: If directory cannot be created
        """
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise OSError(f"Cannot create directory {path}: {e}")
    
    @staticmethod
    def is_path_safe(path: Path) -> bool:
        """
        Check if a path is safe to use (no directory traversal).
        
        Args:
            path: Path to check
            
        Returns:
            True if path is safe
        """
        try:
            # Resolve the path and check if it's within expected bounds
            resolved = path.resolve()
            # Basic check for directory traversal attempts
            path_str = str(resolved)
            return '..' not in path_str.split(os.sep)
        except Exception:
            return False


class PlatformInfo:
    """Platform information utilities."""
    
    @staticmethod
    def get_platform_name() -> str:
        """
        Get human-readable platform name.
        
        Returns:
            Platform name (e.g., 'Windows', 'macOS', 'Linux')
        """
        if sys.platform == 'win32':
            return 'Windows'
        elif sys.platform == 'darwin':
            return 'macOS'
        elif sys.platform.startswith('linux'):
            return 'Linux'
        else:
            return sys.platform.capitalize()
    
    @staticmethod
    def get_platform_version() -> str:
        """
        Get platform version information.
        
        Returns:
            Platform version string
        """
        try:
            return platform.platform()
        except Exception:
            return f"{PlatformInfo.get_platform_name()} (version unknown)"
    
    @staticmethod
    def is_windows() -> bool:
        """Check if running on Windows."""
        return sys.platform == 'win32'
    
    @staticmethod
    def is_macos() -> bool:
        """Check if running on macOS."""
        return sys.platform == 'darwin'
    
    @staticmethod
    def is_linux() -> bool:
        """Check if running on Linux."""
        return sys.platform.startswith('linux')
    
    @staticmethod
    def get_python_version() -> str:
        """Get Python version information."""
        return f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"


# Global terminal capabilities instance
terminal_capabilities = TerminalCapabilities()