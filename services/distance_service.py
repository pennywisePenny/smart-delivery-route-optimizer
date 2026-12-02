"""Look up a single road's driving distance using an OSM-based OSRM server."""
from threading import Lock
from time import monotonic

import requests

from core.checks import ValidationError, weight
from core.models import Location
from settings import OSRM_BASE_URL

_lock = Lock()
_next_request = 0.0


def _reserve_request() -> None:
    """Enforce the public provider's one-request-per-second limit across sessions."""
    global _next_request
    with _lock:
        now = monotonic()
        if now < _next_request:
            raise ValidationError("Please wait a second before fetching another distance.")
        _next_request = now + 1.0


def fetch_driving_distance(source: Location, destination: Location) -> float:
    """Return kilometres along the provider's recommended car route in the selected direction."""
    if source.id == destination.id:
        raise ValidationError("Choose two different locations.")
    points = ";".join(f"{p.longitude:.7f},{p.latitude:.7f}" for p in (source, destination))
    url = f"{OSRM_BASE_URL.rstrip('/')}/route/v1/driving/{points}"
    _reserve_request()
    try:
        response = requests.get(
            url, params={"overview": "false", "steps": "false", "radiuses": "1000;1000"},
            headers={"User-Agent": "SmartDeliveryRouteOptimizer/1.1", "Accept": "application/json"},
            timeout=(4, 10),
        )
        if response.status_code == 429:
            raise ValidationError("The distance service is busy. Try again later or enter a distance.")
        if response.status_code != 400:
            response.raise_for_status()
        data = response.json()
        if data["code"] in ("NoRoute", "NoSegment"):
            raise ValidationError("No driving route was found. Check the coordinates or enter a distance.")
        if response.status_code != 200 or data["code"] != "Ok":
            raise ValidationError("The provider could not calculate this distance. Check the locations or enter a distance.")
        metres = data["routes"][0]["distance"]
        weight(metres)
        return metres / 1000
    except requests.exceptions.JSONDecodeError as exc:
        raise ValidationError("The distance service returned an unreadable response. Try again or enter a distance.") from exc
    except requests.RequestException as exc:
        raise ValidationError("The distance service is unavailable. Try again later or enter a distance.") from exc
    except (KeyError, TypeError, IndexError) as exc:
        raise ValidationError("The distance service returned an incomplete route. Try again or enter a distance.") from exc
