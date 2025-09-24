#!/usr/bin/env python3
"""Debug script to test weather data retrieval."""

import sys
from weather_cli.services.location_service import LocationService
from weather_cli.services.weather_service import WeatherService
from weather_cli.services.alert_service import AlertService
from weather_cli.services.api_client import APIClient

def debug_weather_retrieval(zip_code):
    """Debug the full weather retrieval process."""
    print(f"🌤️ Debugging weather retrieval for {zip_code}")
    print("=" * 50)
    
    try:
        # Step 1: Resolve location
        print("📍 Step 1: Resolving location...")
        location_service = LocationService()
        location = location_service.resolve_zip_code(zip_code)
        print(f"✅ Location resolved: {location.city}, {location.state}")
        print(f"   Coordinates: {location.latitude}, {location.longitude}")
        
        # Step 2: Get weather data
        print("\n🌡️ Step 2: Getting weather data...")
        weather_service = WeatherService()
        
        try:
            weather_data = weather_service.get_current_weather(location)
            print(f"✅ Weather data retrieved:")
            print(f"   Temperature: {weather_data.temperature_f}°F ({weather_data.temperature_c}°C)")
            print(f"   Conditions: {weather_data.conditions}")
            print(f"   Precipitation: {weather_data.precipitation_probability}%")
        except Exception as e:
            print(f"❌ Weather data failed: {e}")
            print(f"   Error type: {type(e).__name__}")
            
            # Debug the Points API call
            print("\n🔍 Debugging Points API...")
            try:
                api_client = APIClient()
                points_url = f"https://api.weather.gov/points/{location.latitude},{location.longitude}"
                print(f"   Points URL: {points_url}")
                
                points_response = api_client.get(points_url)
                print(f"   Points response keys: {list(points_response.keys()) if isinstance(points_response, dict) else 'Not a dict'}")
                
                if isinstance(points_response, dict) and 'properties' in points_response:
                    props = points_response['properties']
                    print(f"   Properties keys: {list(props.keys())}")
                    if 'observationStations' in props:
                        stations_url = props['observationStations']
                        print(f"   Observation stations URL: {stations_url}")
                        
                        # Debug stations API call
                        print("\n🔍 Debugging Stations API...")
                        try:
                            stations_response = api_client.get(stations_url)
                            print(f"   Stations response keys: {list(stations_response.keys()) if isinstance(stations_response, dict) else 'Not a dict'}")
                            
                            if isinstance(stations_response, dict) and 'features' in stations_response:
                                features = stations_response['features']
                                print(f"   Number of stations: {len(features)}")
                                
                                if features:
                                    first_station = features[0]
                                    station_id = first_station.get('id', 'Unknown')
                                    print(f"   First station ID: {station_id}")
                                    
                                    # Debug observations API call
                                    print("\n🔍 Debugging Observations API...")
                                    try:
                                        obs_url = f"https://api.weather.gov/stations/{station_id}/observations/latest"
                                        print(f"   Observations URL: {obs_url}")
                                        
                                        obs_response = api_client.get(obs_url)
                                        print(f"   Observations response keys: {list(obs_response.keys()) if isinstance(obs_response, dict) else 'Not a dict'}")
                                        
                                        if isinstance(obs_response, dict) and 'properties' in obs_response:
                                            obs_props = obs_response['properties']
                                            print(f"   Observation properties keys: {list(obs_props.keys())}")
                                            
                                            # Check for temperature data
                                            if 'temperature' in obs_props:
                                                temp_data = obs_props['temperature']
                                                print(f"   Temperature data: {temp_data}")
                                            else:
                                                print("   ❌ No temperature data in observations")
                                        else:
                                            print(f"   ❌ Invalid observations response: {obs_response}")
                                            
                                    except Exception as obs_error:
                                        print(f"   ❌ Observations API error: {obs_error}")
                                else:
                                    print("   ❌ No stations found")
                            else:
                                print(f"   ❌ Invalid stations response: {stations_response}")
                                
                        except Exception as stations_error:
                            print(f"   ❌ Stations API error: {stations_error}")
                    else:
                        print("   ❌ No observationStations in properties")
                else:
                    print(f"   ❌ Invalid points response: {points_response}")
                    
            except Exception as points_error:
                print(f"   ❌ Points API error: {points_error}")
        
        # Step 3: Get alerts
        print("\n🚨 Step 3: Getting weather alerts...")
        alert_service = AlertService()
        
        try:
            alerts = alert_service.get_active_advisories(location)
            print(f"✅ Alerts retrieved: {len(alerts)} active advisories")
            for i, alert in enumerate(alerts):
                print(f"   {i+1}. {alert.type} ({alert.severity})")
        except Exception as e:
            print(f"❌ Alerts failed: {e}")
            print(f"   Error type: {type(e).__name__}")
        
        return True
        
    except Exception as e:
        print(f"💥 Overall error: {e}")
        print(f"Error type: {type(e).__name__}")
        return False

if __name__ == "__main__":
    zip_code = "90210"
    if len(sys.argv) > 1:
        zip_code = sys.argv[1]
    
    debug_weather_retrieval(zip_code)