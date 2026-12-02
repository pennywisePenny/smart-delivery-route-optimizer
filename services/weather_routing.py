"""Translate current WMO codes into temporary road restrictions for the delivery graph."""
from dataclasses import dataclass
from time import time

from core.checks import ValidationError
from core.models import Location, Network
from services.network_service import set_closures
from services.weather_service import CONDITIONS, request_weather

OPEN_CODES = frozenset({0, 1, 2, 3})
MAX_AGE_SECONDS = 3600
BATCH_SIZE = 50


@dataclass(frozen=True)
class Reading:
    code: int | None
    valid_at: int | None
    issue: str = ""

    @property
    def blocked(self) -> bool:
        """Admit travel only with a verified favourable code."""
        return bool(self.issue) or self.code not in OPEN_CODES


def route_locations(network: Network, origin: str, destinations: list[str]) -> list[Location]:
    """Collect the origin's component and selected endpoints, including candidate detours."""
    neighbors = {key: [] for key in network.locations}
    for road in network.roads.values():
        neighbors[road.source_id].append(road.destination_id)
        neighbors[road.destination_id].append(road.source_id)
    reached = {origin}
    pending = [origin]
    while pending:
        for neighbor in neighbors[pending.pop()]:
            if neighbor not in reached:
                reached.add(neighbor)
                pending.append(neighbor)
    reached.update(destinations)
    return [loc for key, loc in network.locations.items() if key in reached]


def _reading(row, now: float) -> Reading:
    current = row.get("current")
    if not isinstance(current, dict):
        return Reading(None, None, "Missing current conditions")
    code, stamp = current.get("weather_code"), current.get("time")
    if type(code) is not int or code not in CONDITIONS:
        return Reading(code if type(code) is int else None, None, "Unknown or missing weather code")
    if type(stamp) is not int or not -300 <= now - stamp <= MAX_AGE_SECONDS:
        return Reading(code, None, "Missing or out-of-date observation time")
    return Reading(code, stamp)


def fetch_readings(locations: list[Location]) -> dict[str, Reading]:
    """Batch coordinate lookups. An ambiguous or unavailable batch is held from routing."""
    readings = {}
    for start in range(0, len(locations), BATCH_SIZE):
        batch = locations[start:start + BATCH_SIZE]
        try:
            data = request_weather({"latitude": ",".join(str(p.latitude) for p in batch),
                                    "longitude": ",".join(str(p.longitude) for p in batch),
                                    "current": "weather_code", "timezone": "GMT", "timeformat": "unixtime"})
            rows = [data] if isinstance(data, dict) else data
            if not isinstance(rows, list) or len(rows) != len(batch):
                raise ValidationError("Incomplete location batch")
            ordered = {}
            for i, row in enumerate(rows):
                if not isinstance(row, dict):
                    raise ValidationError("Invalid location response")
                idx = row.get("location_id", i)
                if type(idx) is not int or not 0 <= idx < len(batch) or idx in ordered:
                    raise ValidationError("Ambiguous location response")
                ordered[idx] = _reading(row, time())
            readings.update({loc.id: ordered[i] for i, loc in enumerate(batch)})
        except ValidationError as exc:
            # Keep earlier successful batches. Avoid hammering a failing provider.
            readings.update({loc.id: Reading(None, None, str(exc)) for loc in locations[start:]})
            break
    return readings


def apply_restrictions(network: Network, readings: dict[str, Reading]) -> Network:
    """Combine manual closures and weather holds without changing saved road records."""
    if not readings:
        return network
    blocked = {vertex for vertex, reading in readings.items() if reading.blocked}
    return set_closures(network, {r.id for r in network.roads.values()
                                 if r.is_closed or r.source_id in blocked or r.destination_id in blocked})
