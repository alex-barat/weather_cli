"""Unit tests for API client with error handling."""

import json
import unittest
from unittest.mock import patch, Mock, MagicMock
from urllib.error import URLError, HTTPError
from urllib.request import Request

from weather_cli.services.api_client import (
    APIClient, 
    NetworkError, 
    ServiceUnavailableError, 
    RateLimitError, 
    InvalidResponseError
)


class TestAPIClient(unittest.TestCase):
    """Test cases for APIClient class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.client = APIClient(timeout=10, max_retries=2, retry_delay=0.1)
        self.test_url = "https://api.example.com/test"
        self.test_response = {"temperature": 72, "conditions": "sunny"}
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_successful_get_request(self, mock_urlopen):
        """Test successful GET request."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status = 200
        mock_response.read.return_value = json.dumps(self.test_response).encode('utf-8')
        mock_response.__enter__ = Mock(return_value=mock_response)
        mock_response.__exit__ = Mock(return_value=None)
        mock_urlopen.return_value = mock_response
        
        result = self.client.get(self.test_url)
        
        self.assertEqual(result, self.test_response)
        mock_urlopen.assert_called_once()
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_get_request_with_params(self, mock_urlopen):
        """Test GET request with query parameters."""
        mock_response = Mock()
        mock_response.status = 200
        mock_response.read.return_value = json.dumps(self.test_response).encode('utf-8')
        mock_response.__enter__ = Mock(return_value=mock_response)
        mock_response.__exit__ = Mock(return_value=None)
        mock_urlopen.return_value = mock_response
        
        params = {"zip": "12345", "format": "json"}
        self.client.get(self.test_url, params=params)
        
        # Verify URL was constructed with parameters
        call_args = mock_urlopen.call_args[0]
        request = call_args[0]
        self.assertIn("zip=12345", request.full_url)
        self.assertIn("format=json", request.full_url)
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_get_request_with_headers(self, mock_urlopen):
        """Test GET request with custom headers."""
        mock_response = Mock()
        mock_response.status = 200
        mock_response.read.return_value = json.dumps(self.test_response).encode('utf-8')
        mock_response.__enter__ = Mock(return_value=mock_response)
        mock_response.__exit__ = Mock(return_value=None)
        mock_urlopen.return_value = mock_response
        
        headers = {"Accept": "application/json"}
        self.client.get(self.test_url, headers=headers)
        
        # Verify headers were included
        call_args = mock_urlopen.call_args[0]
        request = call_args[0]
        self.assertEqual(request.headers["Accept"], "application/json")
        self.assertEqual(request.headers["User-agent"], "Weather-CLI/1.0")
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_timeout_enforcement(self, mock_urlopen):
        """Test that timeout is enforced with maximum of 30 seconds."""
        # Test with timeout > 30 seconds
        client = APIClient(timeout=60)
        self.assertEqual(client.timeout, 30)
        
        # Test with timeout <= 30 seconds
        client = APIClient(timeout=15)
        self.assertEqual(client.timeout, 15)
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_network_timeout_error(self, mock_urlopen):
        """Test handling of network timeout errors."""
        mock_urlopen.side_effect = URLError("timeout")
        
        with self.assertRaises(NetworkError) as context:
            self.client.get(self.test_url)
        
        self.assertIn("timed out", str(context.exception))
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_dns_resolution_error(self, mock_urlopen):
        """Test handling of DNS resolution errors."""
        mock_urlopen.side_effect = URLError("name resolution failed")
        
        with self.assertRaises(NetworkError) as context:
            self.client.get(self.test_url)
        
        self.assertIn("resolve hostname", str(context.exception))
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_general_network_error(self, mock_urlopen):
        """Test handling of general network errors."""
        mock_urlopen.side_effect = URLError("Connection refused")
        
        with self.assertRaises(NetworkError) as context:
            self.client.get(self.test_url)
        
        self.assertIn("Network error", str(context.exception))
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_os_error_handling(self, mock_urlopen):
        """Test handling of OS-level network errors."""
        mock_urlopen.side_effect = OSError("Network is unreachable")
        
        with self.assertRaises(NetworkError) as context:
            self.client.get(self.test_url)
        
        self.assertIn("Network connectivity error", str(context.exception))
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_http_404_error(self, mock_urlopen):
        """Test handling of HTTP 404 errors."""
        mock_urlopen.side_effect = HTTPError(
            self.test_url, 404, "Not Found", {}, None
        )
        
        with self.assertRaises(InvalidResponseError) as context:
            self.client.get(self.test_url)
        
        self.assertIn("not found", str(context.exception))
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_http_429_rate_limit_error(self, mock_urlopen):
        """Test handling of HTTP 429 rate limit errors."""
        mock_urlopen.side_effect = HTTPError(
            self.test_url, 429, "Too Many Requests", {}, None
        )
        
        with self.assertRaises(RateLimitError) as context:
            self.client.get(self.test_url)
        
        self.assertIn("rate limit exceeded", str(context.exception))
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_http_500_server_error(self, mock_urlopen):
        """Test handling of HTTP 500 server errors."""
        mock_urlopen.side_effect = HTTPError(
            self.test_url, 500, "Internal Server Error", {}, None
        )
        
        with self.assertRaises(ServiceUnavailableError) as context:
            self.client.get(self.test_url)
        
        self.assertIn("service unavailable", str(context.exception))
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_http_503_service_unavailable(self, mock_urlopen):
        """Test handling of HTTP 503 service unavailable errors."""
        mock_urlopen.side_effect = HTTPError(
            self.test_url, 503, "Service Unavailable", {}, None
        )
        
        with self.assertRaises(ServiceUnavailableError) as context:
            self.client.get(self.test_url)
        
        self.assertIn("service unavailable", str(context.exception))
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_invalid_json_response(self, mock_urlopen):
        """Test handling of invalid JSON responses."""
        mock_response = Mock()
        mock_response.status = 200
        mock_response.read.return_value = b"invalid json {"
        mock_response.__enter__ = Mock(return_value=mock_response)
        mock_response.__exit__ = Mock(return_value=None)
        mock_urlopen.return_value = mock_response
        
        with self.assertRaises(InvalidResponseError) as context:
            self.client.get(self.test_url)
        
        self.assertIn("Invalid JSON", str(context.exception))
    
    @patch('weather_cli.services.api_client.urlopen')
    @patch('weather_cli.services.api_client.time.sleep')
    def test_retry_logic_with_network_error(self, mock_sleep, mock_urlopen):
        """Test retry logic with network errors."""
        # First two calls fail, third succeeds
        mock_urlopen.side_effect = [
            URLError("Connection refused"),
            URLError("Connection refused"),
            self._create_mock_response(self.test_response)
        ]
        
        result = self.client.get(self.test_url)
        
        self.assertEqual(result, self.test_response)
        self.assertEqual(mock_urlopen.call_count, 3)
        self.assertEqual(mock_sleep.call_count, 2)
        
        # Verify exponential backoff delays
        sleep_calls = [call[0][0] for call in mock_sleep.call_args_list]
        self.assertEqual(sleep_calls[0], 0.1)  # First retry delay
        self.assertEqual(sleep_calls[1], 0.2)  # Second retry delay (doubled)
    
    @patch('weather_cli.services.api_client.urlopen')
    @patch('weather_cli.services.api_client.time.sleep')
    def test_retry_logic_with_rate_limit(self, mock_sleep, mock_urlopen):
        """Test retry logic with rate limit errors."""
        # First call fails with rate limit, second succeeds
        mock_urlopen.side_effect = [
            HTTPError(self.test_url, 429, "Too Many Requests", {}, None),
            self._create_mock_response(self.test_response)
        ]
        
        result = self.client.get(self.test_url)
        
        self.assertEqual(result, self.test_response)
        self.assertEqual(mock_urlopen.call_count, 2)
        mock_sleep.assert_called_once_with(0.1)
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_retry_exhaustion(self, mock_urlopen):
        """Test behavior when all retries are exhausted."""
        mock_urlopen.side_effect = URLError("Connection refused")
        
        with self.assertRaises(NetworkError):
            self.client.get(self.test_url)
        
        # Should try initial request + max_retries
        self.assertEqual(mock_urlopen.call_count, 3)  # 1 + 2 retries
    
    @patch('weather_cli.services.api_client.urlopen')
    def test_no_retry_for_invalid_response(self, mock_urlopen):
        """Test that invalid response errors are not retried."""
        mock_urlopen.side_effect = HTTPError(
            self.test_url, 400, "Bad Request", {}, None
        )
        
        with self.assertRaises(InvalidResponseError):
            self.client.get(self.test_url)
        
        # Should only try once, no retries for 4xx errors (except 429)
        self.assertEqual(mock_urlopen.call_count, 1)
    
    def test_backoff_delay_calculation(self):
        """Test exponential backoff delay calculation."""
        self.assertEqual(self.client._calculate_backoff_delay(0), 0.1)
        self.assertEqual(self.client._calculate_backoff_delay(1), 0.2)
        self.assertEqual(self.client._calculate_backoff_delay(2), 0.4)
        self.assertEqual(self.client._calculate_backoff_delay(3), 0.8)
    
    def _create_mock_response(self, data):
        """Helper method to create mock HTTP response."""
        mock_response = Mock()
        mock_response.status = 200
        mock_response.read.return_value = json.dumps(data).encode('utf-8')
        mock_response.__enter__ = Mock(return_value=mock_response)
        mock_response.__exit__ = Mock(return_value=None)
        return mock_response


if __name__ == '__main__':
    unittest.main()