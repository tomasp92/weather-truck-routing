"""Which external provider answers each need.

To change one, write an adapter with the same methods (see base.py) and put it
here. Nothing outside this package knows a provider's URLs or formats.
"""

from .base import PlaceProvider, RoutingProvider, WeatherProvider
from .national_weather_service import NationalWeatherService
from .open_meteo_places import OpenMeteoPlaces
from .open_meteo_weather import OpenMeteoWeather
from .osrm import Osrm
from .us_cities import SimilarUsCities, UsCitiesByName
from .valhalla import Valhalla

# In order of preference: the next one is used when the previous one falls short.
# Valhalla goes first because it has a truck profile. OSRM only knows cars.
ROUTING_PROVIDERS: tuple[RoutingProvider, ...] = (Valhalla(), Osrm())
# Open-Meteo goes first because its rain and snow are hourly, and reach further.
WEATHER_PROVIDERS: tuple[WeatherProvider, ...] = (OpenMeteoWeather(), NationalWeatherService())
# Open-Meteo is for the towns that are too small for our list. It does not forgive
# typos, so what it does not know either is compared with similar names.
PLACE_PROVIDERS: tuple[PlaceProvider, ...] = (
    UsCitiesByName(),
    OpenMeteoPlaces(),
    SimilarUsCities(),
)
