"""Distance-optimized OpenStreetMap driving geometry for an ordered graph path."""
from dataclasses import dataclass
from threading import Lock
from time import monotonic, sleep

import requests

from core.checks import ValidationError, weight
from settings import STREET_ROUTE_URL

Point = tuple[float, float]  # latitude, longitude as expected by Folium
MAX_POINTS = 20
_lock = Lock()
_last_start = float("-inf")


@dataclass(frozen=True)
class StreetShape:
    points: tuple[Point, ...]
    distance_km: float


def _pace_request():
    global _last_start
    with _lock:
        remaining = 1 - (monotonic() - _last_start)
        if remaining > 0:
            sleep(remaining)
        _last_start = monotonic()


def fetch_street_shape(stops: tuple[Point, ...], avoid: tuple[Point, ...]) -> StreetShape:
    """Request shortest car routing through every stop; keep the result in Leaflet order."""
    if not 2 <= len(stops) <= MAX_POINTS:
        raise ValidationError(f"A street-map section needs 2–{MAX_POINTS} locations.")
    payload = {
        "locations": [{"lat": lat, "lon": lon, "type": "break", "search_cutoff": 1000} for lat, lon in stops],
        "costing": "auto", "costing_options": {"auto": {"shortest": True, "disable_hierarchy_pruning": True}},
        "format": "osrm", "shape_format": "geojson", "directions_type": "none",
    }
    if avoid:
        payload["exclude_locations"] = [{"lat": lat, "lon": lon} for lat, lon in avoid]
    _pace_request()
    try:
        response = requests.post(STREET_ROUTE_URL, json=payload, timeout=(4, 12),
                                 headers={"User-Agent": "SmartDeliveryRouteOptimizer/1.3",
                                          "X-Client-Id": "SmartDeliveryRouteOptimizer"})
        if response.status_code == 429:
            raise ValidationError("The street-map service is busy. Retry in a moment.")
        if response.status_code in (400, 404):
            raise ValidationError("The street router could not connect these stops with the requested restrictions.")
        response.raise_for_status()
        data = response.json()
        if data.get("code") != "Ok":
            raise ValidationError("No driving geometry was returned for this route.")
        route = data["routes"][0]
        geometry = route["geometry"]
        if geometry["type"] != "LineString" or len(geometry["coordinates"]) < 2 or len(route["legs"]) != len(stops) - 1:
            raise ValueError("Incomplete street geometry")
        points = []
        for lon, lat in geometry["coordinates"]:
            if (type(lat) not in (int, float) or type(lon) not in (int, float)
                    or not -90 <= lat <= 90 or not -180 <= lon <= 180):
                raise ValueError("Invalid street coordinate")
            points.append((lat, lon))
        weight(route["distance"])
        return StreetShape(tuple(points), route["distance"] / 1000)
    except ValidationError:
        raise
    except requests.exceptions.JSONDecodeError as exc:
        raise ValidationError("The street-map service returned unreadable geometry.") from exc
    except requests.RequestException as exc:
        raise ValidationError("The street-map service is unavailable. Retry or select Graph connections.") from exc
    except (KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
        raise ValidationError("The street-map service returned incomplete geometry.") from exc
