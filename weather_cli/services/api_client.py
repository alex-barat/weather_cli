"""HTTP client with error handling for weather API requests."""

import json
import time
from typing import Dict, Any, Optional
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from urllib.parse import urlencode


class APIClientError(Exception):
    """Base exception for API client errors."""
    pass


class NetworkError(APIClientError):
    """Raised when network connectivity issues occur."""
    pass


class ServiceUnavailableError(APIClientError):
    """Raised when the API service is unavailable."""
    pass


class RateLimitError(APIClientError):
    """Raised when API rate limits are exceeded."""
    pass


class InvalidResponseError(APIClientError):
    """Raised when API returns invalid or malformed data."""
    pass


class APIClient:
    """HTTP client with timeout, retry logic, and comprehensive error handling."""
    
    def __init__(self, timeout: int = 30, max_retries: int = 3, retry_delay: float = 1.0):
        """
        Initialize API client.
        
        Args:
            timeout: Request timeout in seconds (max 30 per requirements)
            max_retries: Maximum number of retry attempts
            retry_delay: Initial delay between retries in seconds
        """
        self.timeout = min(timeout, 30)  # Enforce 30-second maximum per requirements
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.user_agent = "Weather-CLI/1.0"
    
    def get(self, url: str, params: Optional[Dict[str, Any]] = None, 
            headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Perform GET request with error handling and retries.
        
        Args:
            url: The URL to request
            params: Optional query parameters
            headers: Optional HTTP headers
            
        Returns:
            Parsed JSON response as dictionary
            
        Raises:
            NetworkError: For network connectivity issues
            ServiceUnavailableError: For 5xx server errors
            RateLimitError: For 429 rate limit errors
            InvalidResponseError: For malformed responses
        """
        if params:
            url = f"{url}?{urlencode(params)}"
        
        request_headers = {"User-Agent": self.user_agent}
        if headers:
            request_headers.update(headers)
        
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                return self._make_request(url, request_headers)
            except RateLimitError as e:
                # Don't retry rate limit errors immediately
                if attempt < self.max_retries:
                    delay = self._calculate_backoff_delay(attempt)
                    time.sleep(delay)
                    last_exception = e
                    continue
                raise
            except (NetworkError, ServiceUnavailableError) as e:
                if attempt < self.max_retries:
                    delay = self._calculate_backoff_delay(attempt)
                    time.sleep(delay)
                    last_exception = e
                    continue
                raise
            except InvalidResponseError:
                # Don't retry invalid response errors
                raise
        
        # If we get here, all retries failed
        if last_exception:
            raise last_exception
    
    def _make_request(self, url: str, headers: Dict[str, str]) -> Dict[str, Any]:
        """
        Make a single HTTP request.
        
        Args:
            url: The URL to request
            headers: HTTP headers
            
        Returns:
            Parsed JSON response
            
        Raises:
            NetworkError: For network connectivity issues
            ServiceUnavailableError: For server errors
            RateLimitError: For rate limit errors
            InvalidResponseError: For malformed responses
        """
        try:
            request = Request(url, headers=headers)
            
            with urlopen(request, timeout=self.timeout) as response:
                if response.status == 200:
                    content = response.read().decode('utf-8')
                    try:
                        return json.loads(content)
                    except json.JSONDecodeError as e:
                        raise InvalidResponseError(f"Invalid JSON response: {e}")
                else:
                    self._handle_http_error(response.status, response.reason)
                    
        except HTTPError as e:
            self._handle_http_error(e.code, e.reason)
        except URLError as e:
            if hasattr(e, 'reason'):
                if 'timeout' in str(e.reason).lower():
                    raise NetworkError("Request timed out. Please check your internet connection.")
                elif 'name resolution' in str(e.reason).lower():
                    raise NetworkError("Unable to resolve hostname. Please check your internet connection.")
                else:
                    raise NetworkError(f"Network error: {e.reason}")
            else:
                raise NetworkError("Network connectivity error")
        except OSError as e:
            # Handle socket errors, connection refused, etc.
            raise NetworkError(f"Network connectivity error: {e}")
    
    def _handle_http_error(self, status_code: int, reason: str) -> None:
        """
        Handle HTTP error status codes.
        
        Args:
            status_code: HTTP status code
            reason: HTTP reason phrase
            
        Raises:
            RateLimitError: For 429 status
            ServiceUnavailableError: For 5xx status
            InvalidResponseError: For 4xx status (except 429)
        """
        if status_code == 429:
            raise RateLimitError("API rate limit exceeded. Please try again later.")
        elif 500 <= status_code < 600:
            raise ServiceUnavailableError(f"Weather service unavailable (HTTP {status_code}): {reason}")
        elif 400 <= status_code < 500:
            if status_code == 404:
                raise InvalidResponseError("Weather data not found for the specified location")
            else:
                raise InvalidResponseError(f"Invalid request (HTTP {status_code}): {reason}")
        else:
            raise ServiceUnavailableError(f"Unexpected HTTP status {status_code}: {reason}")
    
    def _calculate_backoff_delay(self, attempt: int) -> float:
        """
        Calculate exponential backoff delay.
        
        Args:
            attempt: Current attempt number (0-based)
            
        Returns:
            Delay in seconds
        """
        return self.retry_delay * (2 ** attempt)