"""Weather advisory service for fetching active weather alerts."""

from typing import List, Optional, Dict, Any
from datetime import datetime
from weather_cli.models.data_models import Advisory, Location
from weather_cli.services.api_client import APIClient, APIClientError, InvalidResponseError


class AlertService:
    """Service for fetching active weather advisories from the National Weather Service."""
    
    def __init__(self, api_client: Optional[APIClient] = None):
        """
        Initialize alert service.
        
        Args:
            api_client: Optional API client instance. If None, creates a new one.
        """
        self.api_client = api_client or APIClient()
        self.alerts_base_url = "https://api.weather.gov/alerts/active"
    
    def get_active_advisories(self, location: Location) -> List[Advisory]:
        """
        Fetch active weather advisories for a specific location.
        
        Args:
            location: Location object with coordinates
            
        Returns:
            List of Advisory objects for active alerts
            
        Raises:
            APIClientError: For network or API errors
        """
        try:
            # Query alerts by point (lat,lon)
            params = {
                'point': f"{location.latitude},{location.longitude}",
                'status': 'actual',
                'message_type': 'alert'
            }
            
            # Make API request
            response = self.api_client.get(self.alerts_base_url, params=params)
            
            # Parse and return advisories
            advisories = self._parse_alerts_response(response)
            return advisories
            
        except APIClientError:
            # Re-raise API client errors (network, service unavailable, etc.)
            raise
    
    def _parse_alerts_response(self, response: Dict[str, Any]) -> List[Advisory]:
        """
        Parse the NWS alerts API response.
        
        Args:
            response: JSON response from alerts API
            
        Returns:
            List of Advisory objects
            
        Raises:
            InvalidResponseError: If response format is invalid
        """
        try:
            advisories = []
            
            # Check if response has the expected structure
            if 'features' not in response:
                raise InvalidResponseError("Invalid alerts response: missing 'features' field")
            
            features = response['features']
            
            for feature in features:
                if 'properties' not in feature:
                    continue  # Skip malformed features
                
                properties = feature['properties']
                
                # Extract required fields
                advisory_type = properties.get('event', 'Unknown Advisory')
                severity = properties.get('severity', 'Unknown')
                description = properties.get('description', '')
                
                # Parse time fields
                start_time = self._parse_datetime(properties.get('onset'))
                end_time = self._parse_datetime(properties.get('ends'))
                
                # Get URL for full advisory details
                url = properties.get('@id', '')
                
                # Create Advisory object
                advisory = Advisory(
                    type=advisory_type,
                    severity=severity,
                    description=description,
                    start_time=start_time,
                    end_time=end_time,
                    url=url
                )
                
                advisories.append(advisory)
            
            return advisories
            
        except (KeyError, TypeError) as e:
            raise InvalidResponseError(f"Failed to parse alerts response: {e}")
    
    def _parse_datetime(self, datetime_str: Optional[str]) -> Optional[datetime]:
        """
        Parse ISO 8601 datetime string from NWS API.
        
        Args:
            datetime_str: ISO 8601 datetime string or None
            
        Returns:
            datetime object or None if parsing fails
        """
        if not datetime_str:
            return None
        
        try:
            # Handle various ISO 8601 formats from NWS API
            # Remove timezone info for simplicity (NWS uses UTC/local time)
            if datetime_str.endswith('Z'):
                datetime_str = datetime_str[:-1]
            elif '+' in datetime_str:
                datetime_str = datetime_str.split('+')[0]
            elif datetime_str.count('-') > 2:  # Has timezone offset
                # Find the last occurrence of - or + for timezone
                for i, char in enumerate(reversed(datetime_str)):
                    if char in ['-', '+']:
                        datetime_str = datetime_str[:len(datetime_str) - i - 1]
                        break
            
            # Parse the datetime
            # Try different formats that NWS might use
            formats = [
                '%Y-%m-%dT%H:%M:%S',
                '%Y-%m-%dT%H:%M:%S.%f',
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%d'
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(datetime_str, fmt)
                except ValueError:
                    continue
            
            # If none of the formats work, return None
            return None
            
        except (ValueError, AttributeError):
            return None
    
    def group_advisories_by_severity(self, advisories: List[Advisory]) -> Dict[str, List[Advisory]]:
        """
        Group advisories by severity level for organized display.
        
        Args:
            advisories: List of Advisory objects
            
        Returns:
            Dictionary with severity levels as keys and lists of advisories as values
        """
        severity_order = ['Extreme', 'Severe', 'Moderate', 'Minor', 'Unknown']
        grouped = {severity: [] for severity in severity_order}
        
        for advisory in advisories:
            severity = advisory.severity
            if severity not in grouped:
                grouped['Unknown'].append(advisory)
            else:
                grouped[severity].append(advisory)
        
        # Remove empty severity levels
        return {k: v for k, v in grouped.items() if v}
    
    def group_advisories_by_type(self, advisories: List[Advisory]) -> Dict[str, List[Advisory]]:
        """
        Group advisories by type for organized display.
        
        Args:
            advisories: List of Advisory objects
            
        Returns:
            Dictionary with advisory types as keys and lists of advisories as values
        """
        grouped = {}
        
        for advisory in advisories:
            advisory_type = advisory.type
            if advisory_type not in grouped:
                grouped[advisory_type] = []
            grouped[advisory_type].append(advisory)
        
        return grouped