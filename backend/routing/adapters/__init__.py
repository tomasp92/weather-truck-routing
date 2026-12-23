"""Which external provider answers each need.

To change one, write an adapter with the same methods (see base.py) and put it
here. Nothing outside this package knows a provider's URLs or formats.
"""

from .base import PlaceProvider, RoutingProvider, WeatherProvider
from .open_meteo_places import OpenMeteoPlaces
from .open_meteo_weather import OpenMeteoWeather
from .osrm import Osrm
from .valhalla import Valhalla

# In order of preference: the next one is used when the previous one falls short.
# Valhalla goes first because it has a truck profile. OSRM only knows cars.
ROUTING_PROVIDERS: tuple[RoutingProvider, ...] = (Valhalla(), Osrm())
WEATHER_PROVIDER: WeatherProvider = OpenMeteoWeather()
PLACE_PROVIDER: PlaceProvider = OpenMeteoPlaces()
