#!/usr/bin/env python3
"""Debug script to test location resolution."""

import sys
from weather_cli.services.location_service import LocationService, LocationNotFoundError
from weather_cli.services.api_client import APIClient, NetworkError, ServiceUnavailableError

def test_location_resolution(zip_code):
    """Test location resolution for a specific zip code."""
    print(f"Testing zip code: {zip_code}")
    
    try:
        # Create location service
        location_service = LocationService()
        
        # Try to resolve the zip code
        print("Attempting to resolve location...")
        location = location_service.resolve_zip_code(zip_code)
        
        print("✅ Success!")
        print(f"  Zip Code: {location.zip_code}")
        print(f"  City: {location.city}")
        print(f"  State: {location.state}")
        print(f"  Latitude: {location.latitude}")
        print(f"  Longitude: {location.longitude}")
        
        return True
        
    except LocationNotFoundError as e:
        print(f"❌ Location not found: {e}")
        return False
        
    except NetworkError as e:
        print(f"🌐 Network error: {e}")
        return False
        
    except ServiceUnavailableError as e:
        print(f"🚫 Service unavailable: {e}")
        return False
        
    except Exception as e:
        print(f"💥 Unexpected error: {e}")
        print(f"Error type: {type(e).__name__}")
        return False

def test_api_directly(zip_code):
    """Test the Census API directly."""
    print(f"\n🔍 Testing Census API directly for {zip_code}...")
    
    try:
        api_client = APIClient()
        url = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
        params = {
            'address': zip_code,
            'benchmark': 'Public_AR_Current',
            'format': 'json'
        }
        
        print(f"Making request to: {url}")
        print(f"Parameters: {params}")
        
        response = api_client.get(url, params=params)
        print(f"✅ API Response received:")
        print(f"Response keys: {list(response.keys()) if isinstance(response, dict) else 'Not a dict'}")
        
        if isinstance(response, dict) and 'result' in response:
            result = response['result']
            print(f"Result keys: {list(result.keys()) if isinstance(result, dict) else 'Not a dict'}")
            
            if 'addressMatches' in result:
                matches = result['addressMatches']
                print(f"Address matches found: {len(matches)}")
                
                if matches:
                    first_match = matches[0]
                    print(f"First match keys: {list(first_match.keys()) if isinstance(first_match, dict) else 'Not a dict'}")
                    print(f"First match: {first_match}")
                else:
                    print("No address matches in response")
            else:
                print("No 'addressMatches' field in result")
        else:
            print("No 'result' field in response")
            print(f"Full response: {response}")
        
        return True
        
    except Exception as e:
        print(f"❌ API test failed: {e}")
        print(f"Error type: {type(e).__name__}")
        return False

if __name__ == "__main__":
    # Test zip codes
    test_zip_codes = ["10001", "90210", "12345", "60601"]
    
    if len(sys.argv) > 1:
        test_zip_codes = [sys.argv[1]]
    
    print("🧪 Location Resolution Debug Tool")
    print("=" * 40)
    
    for zip_code in test_zip_codes:
        print(f"\n📍 Testing {zip_code}")
        print("-" * 20)
        
        # Test through location service
        success = test_location_resolution(zip_code)
        
        if not success:
            # Test API directly if location service failed
            test_api_directly(zip_code)
        
        print()