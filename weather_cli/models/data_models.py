"""Core data models for weather CLI application."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class Location:
    """Geographic location with zip code and coordinates."""
    zip_code: str
    latitude: float
    longitude: float
    city: str
    state: str


@dataclass
class WeatherData:
    """Current weather conditions."""
    temperature_f: float
    temperature_c: float
    precipitation_probability: int
    conditions: str
    location: str


@dataclass
class Advisory:
    """Weather advisory or alert."""
    type: str
    severity: str
    description: str
    start_time: datetime
    end_time: datetime
    url: str