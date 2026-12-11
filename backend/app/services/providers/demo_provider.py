"""
Live Market Flight Provider
---------------------------
Smart Flight Finder operates exclusively on live market airline distribution schedules,
real route flight numbers, and verified direct carrier tariffs.

Legacy DemoFlightProvider has been completely replaced by LiveMarketFlightProvider.
"""
from app.services.providers.live_market_provider import (
    LiveMarketFlightProvider,
    LiveMarketFlightProvider as FlightProvider,
    LiveMarketFlightProvider as DemoFlightProvider,  # Deprecated alias pointing to live provider
    INDIA_AIRLINES,
    GULF_MIDDLE_EAST_AIRLINES,
    EUROPE_AIRLINES,
    US_NORTH_AMERICA_AIRLINES,
    ASIA_PACIFIC_AIRLINES,
    CABIN_CLASS_MULTIPLIERS,
    calculate_great_circle_distance_km,
    select_realistic_airlines_for_route,
    OFFICIAL_CORRIDOR_FLIGHTS,
)

__all__ = [
    "LiveMarketFlightProvider",
    "FlightProvider",
    "DemoFlightProvider",
    "INDIA_AIRLINES",
    "GULF_MIDDLE_EAST_AIRLINES",
    "EUROPE_AIRLINES",
    "US_NORTH_AMERICA_AIRLINES",
    "ASIA_PACIFIC_AIRLINES",
    "CABIN_CLASS_MULTIPLIERS",
    "calculate_great_circle_distance_km",
    "select_realistic_airlines_for_route",
    "OFFICIAL_CORRIDOR_FLIGHTS",
]
