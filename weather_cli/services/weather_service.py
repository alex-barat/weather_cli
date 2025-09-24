"""Weather data retrieval service using National Weather Service API."""

from typing import Optional
from weather_cli.models.data_models import WeatherData, Location
from weather_cli.services.api_client import APIClient, APIClientError, InvalidResponseError


class WeatherDataNotFoundError(Exception):
    """Raised when weather data cannot be retrieved for a location."""
    pass


class WeatherService:
    """Service for retrieving current weather conditions from National Weather Service."""
    
    def __init__(self, api_client: Optional[APIClient] = None):
        """
        Initialize weather service.
        
        Args:
            api_client: Optional API client instance. If None, creates a new one.
        """
        self.api_client = api_client or APIClient()
        self.nws_base_url = "https://api.weather.gov"
    
    def get_current_weather(self, location: Location) -> WeatherData:
        """
        Retrieve current weather conditions for a location.
        
        Args:
            location: Location object with coordinates
            
        Returns:
            WeatherData object with current conditions
            
        Raises:
            WeatherDataNotFoundError: If weather data cannot be retrieved
            APIClientError: For network or API errors
        """
        try:
            # Step 1: Get forecast office and grid coordinates from Points API
            points_data = self._get_points_data(location.latitude, location.longitude)
            
            # Step 2: Get observation station from forecast office
            observation_station_url = self._get_observation_station_url(points_data)
            
            # Step 3: Get current observations from station
            current_observations = self._get_current_observations(observation_station_url)
            
            # Step 4: Parse and return weather data
            weather_data = self._parse_weather_data(current_observations, location)
            return weather_data
            
        except InvalidResponseError as e:
            if "not found" in str(e).lower():
                raise WeatherDataNotFoundError(f"Weather data not available for {location.city}, {location.state}")
            raise
        except APIClientError:
            # Re-raise API client errors (network, service unavailable, etc.)
            raise
    
    def _get_points_data(self, latitude: float, longitude: float) -> dict:
        """
        Get forecast office and grid data from NWS Points API.
        
        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            
        Returns:
            Points API response data
            
        Raises:
            APIClientError: For API errors
        """
        url = f"{self.nws_base_url}/points/{latitude:.4f},{longitude:.4f}"
        
        try:
            response = self.api_client.get(url)
            
            if 'properties' not in response:
                raise InvalidResponseError("Invalid Points API response: missing properties")
            
            return response['properties']
            
        except APIClientError:
            raise
    
    def _get_observation_station_url(self, points_data: dict) -> str:
        """
        Extract observation station URL from points data.
        
        Args:
            points_data: Points API response properties
            
        Returns:
            URL for observation stations
            
        Raises:
            InvalidResponseError: If observation stations URL not found
        """
        if 'observationStations' not in points_data:
            raise InvalidResponseError("No observation stations found for location")
        
        stations_url = points_data['observationStations']
        
        # Get the list of observation stations
        try:
            stations_response = self.api_client.get(stations_url)
            
            if 'features' not in stations_response or not stations_response['features']:
                raise InvalidResponseError("No observation stations available")
            
            # Get the first available station
            first_station = stations_response['features'][0]
            if 'id' not in first_station:
                raise InvalidResponseError("Invalid station data")
            
            station_id = first_station['id']
            
            # Extract station identifier from URL if needed
            if station_id.startswith('http'):
                # Extract the station code from the URL (e.g., KSMO from https://api.weather.gov/stations/KSMO)
                station_id = station_id.split('/')[-1]
            
            return f"{self.nws_base_url}/stations/{station_id}/observations/latest"
            
        except APIClientError:
            raise
    
    def _get_current_observations(self, observation_url: str) -> dict:
        """
        Get current weather observations from station.
        
        Args:
            observation_url: URL for latest observations
            
        Returns:
            Current observations data
            
        Raises:
            APIClientError: For API errors
        """
        try:
            response = self.api_client.get(observation_url)
            
            if 'properties' not in response:
                raise InvalidResponseError("Invalid observations response: missing properties")
            
            return response['properties']
            
        except APIClientError:
            raise
    
    def _parse_weather_data(self, observations: dict, location: Location) -> WeatherData:
        """
        Parse weather observations into WeatherData object.
        
        Args:
            observations: Weather observations from NWS API
            location: Location information
            
        Returns:
            WeatherData object
            
        Raises:
            InvalidResponseError: If required data is missing or invalid
        """
        try:
            # Extract temperature
            temperature_c = self._extract_temperature(observations)
            temperature_f = self._celsius_to_fahrenheit(temperature_c)
            
            # Extract precipitation probability (may not always be available)
            precipitation_probability = self._extract_precipitation_probability(observations)
            
            # Extract weather conditions
            conditions = self._extract_conditions(observations)
            
            # Create location string
            location_str = f"{location.city}, {location.state}"
            
            return WeatherData(
                temperature_f=temperature_f,
                temperature_c=temperature_c,
                precipitation_probability=precipitation_probability,
                conditions=conditions,
                location=location_str
            )
            
        except (KeyError, ValueError, TypeError) as e:
            raise InvalidResponseError(f"Failed to parse weather data: {e}")
    
    def _extract_temperature(self, observations: dict) -> float:
        """
        Extract temperature from observations.
        
        Args:
            observations: Weather observations
            
        Returns:
            Temperature in Celsius
            
        Raises:
            InvalidResponseError: If temperature data is missing or invalid
        """
        if 'temperature' not in observations:
            raise InvalidResponseError("Temperature data not available")
        
        temp_data = observations['temperature']
        
        if temp_data is None or 'value' not in temp_data or temp_data['value'] is None:
            raise InvalidResponseError("Temperature value not available")
        
        return float(temp_data['value'])
    
    def _extract_precipitation_probability(self, observations: dict) -> int:
        """
        Extract precipitation probability from observations.
        
        Args:
            observations: Weather observations
            
        Returns:
            Precipitation probability as percentage (0-100)
        """
        # Precipitation probability is not always available in current observations
        # It's more commonly found in forecast data
        # For current observations, we'll default to 0 if not available
        
        if 'precipitationLastHour' in observations:
            precip_data = observations['precipitationLastHour']
            if precip_data and 'value' in precip_data and precip_data['value'] is not None:
                # If there was recent precipitation, assume higher probability
                precip_mm = float(precip_data['value'])
                if precip_mm > 0:
                    return min(100, int(precip_mm * 10))  # Rough estimation
        
        # Default to 0% if no precipitation data available
        return 0
    
    def _extract_conditions(self, observations: dict) -> str:
        """
        Extract weather conditions description.
        
        Args:
            observations: Weather observations
            
        Returns:
            Weather conditions string
        """
        if 'textDescription' in observations and observations['textDescription']:
            return observations['textDescription']
        
        # Fallback to weather icon description if available
        if 'icon' in observations and observations['icon']:
            icon_url = observations['icon']
            # Extract condition from icon URL (e.g., "day/clear" -> "Clear")
            if '/' in icon_url:
                condition = icon_url.split('/')[-1].split('?')[0]
                return condition.replace('_', ' ').title()
        
        return "Unknown"
    
    def _celsius_to_fahrenheit(self, celsius: float) -> float:
        """
        Convert Celsius to Fahrenheit.
        
        Args:
            celsius: Temperature in Celsius
            
        Returns:
            Temperature in Fahrenheit
        """
        return (celsius * 9/5) + 32