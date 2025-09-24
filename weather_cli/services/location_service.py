"""Location resolution service for converting zip codes to coordinates."""

from typing import Optional
from weather_cli.models.data_models import Location
from weather_cli.services.api_client import APIClient, APIClientError, InvalidResponseError


class LocationNotFoundError(Exception):
    """Raised when a zip code cannot be resolved to a location."""
    pass


class LocationService:
    """Service for resolving zip codes to geographic coordinates and location data."""
    
    def __init__(self, api_client: Optional[APIClient] = None):
        """
        Initialize location service.
        
        Args:
            api_client: Optional API client instance. If None, creates a new one.
        """
        self.api_client = api_client or APIClient()
        # Use USPS ZIP Code API or alternative approach
        self.geocoding_base_url = "https://api.zippopotam.us/us"
    
    def resolve_zip_code(self, zip_code: str) -> Location:
        """
        Convert a zip code to geographic coordinates and location information.
        
        Args:
            zip_code: The zip code to resolve (5-digit or 5+4 format)
            
        Returns:
            Location object with coordinates and location details
            
        Raises:
            LocationNotFoundError: If the zip code cannot be resolved
            APIClientError: For network or API errors
        """
        try:
            # Clean zip code (remove +4 extension for API call)
            clean_zip = zip_code.split('-')[0] if '-' in zip_code else zip_code
            
            # Make API request to Zippopotam.us (free zip code API)
            url = f"{self.geocoding_base_url}/{clean_zip}"
            response = self.api_client.get(url)
            
            # Parse response
            location = self._parse_zippopotam_response(response, zip_code)
            return location
            
        except InvalidResponseError as e:
            if "not found" in str(e).lower() or "404" in str(e):
                raise LocationNotFoundError(f"No location found for zip code {zip_code}")
            raise
        except APIClientError:
            # Re-raise API client errors (network, service unavailable, etc.)
            raise
    
    def _parse_zippopotam_response(self, response: dict, zip_code: str) -> Location:
        """
        Parse the Zippopotam.us API response.
        
        Args:
            response: JSON response from Zippopotam API
            zip_code: Original zip code for reference
            
        Returns:
            Location object
            
        Raises:
            LocationNotFoundError: If no valid location found in response
            InvalidResponseError: If response format is invalid
        """
        try:
            # Check if response has the expected structure
            if 'places' not in response:
                raise LocationNotFoundError(f"No location found for zip code {zip_code}")
            
            places = response['places']
            if not places:
                raise LocationNotFoundError(f"No location found for zip code {zip_code}")
            
            # Get the first place
            place = places[0]
            
            # Extract coordinates
            if 'latitude' not in place or 'longitude' not in place:
                raise InvalidResponseError("Invalid response: missing coordinates")
            
            latitude = float(place['latitude'])
            longitude = float(place['longitude'])
            
            # Extract location details
            city = place.get('place name', 'Unknown')
            state = place.get('state abbreviation', 'Unknown')
            
            # Create and return Location object
            return Location(
                zip_code=zip_code,
                latitude=latitude,
                longitude=longitude,
                city=city,
                state=state
            )
            
        except (KeyError, ValueError, TypeError) as e:
            raise InvalidResponseError(f"Failed to parse zip code response: {e}")