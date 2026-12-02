"""Resource limits and browser tile configuration for a small local demonstration."""
import os

MAX_LOCATIONS = 500
MAX_ROADS = 2000
MAX_STOPS = 50
MAX_JSON_BYTES = 2 * 1024 * 1024
MAX_NAME = 100
MAX_TRACE_VERTICES = 100
DEFAULT_SPEED = 40.0
OSRM_BASE_URL = os.environ.get("DELIVERY_OSRM_URL", "https://routing.openstreetmap.de/routed-car")
STREET_ROUTE_URL = os.environ.get("DELIVERY_VALHALLA_URL", "https://valhalla1.openstreetmap.de/route")
TILE_URL = os.environ.get("DELIVERY_TILE_URL", "https://tile.openstreetmap.org/{z}/{x}/{y}.png")
TILE_ATTRIBUTION = os.environ.get(
    "DELIVERY_TILE_ATTRIBUTION",
    '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
)
