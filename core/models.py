"""Data exchanged by the routing engine, services and views."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Location:
    id: str
    name: str
    latitude: float
    longitude: float
    location_type: str


@dataclass(frozen=True)
class Road:
    id: str
    source_id: str
    destination_id: str
    distance_km: float
    is_closed: bool = False


@dataclass
class Network:
    locations: dict[str, Location] = field(default_factory=dict)
    roads: dict[str, Road] = field(default_factory=dict)


@dataclass
class RouteResult:
    reachable: bool
    path: list[str]
    road_ids: list[str]
    total_distance_km: float | None
    estimated_time_minutes: float | None
    visited_nodes: list[str]
    execution_time_ms: float
    message: str


@dataclass(frozen=True)
class DeliveryStop:
    location_id: str
    priority: int
    input_order: int


@dataclass
class DeliveryPlan:
    completed: bool
    ordered_stops: list[str]
    completed_stops: list[str]
    remaining_stops: list[str]
    legs: list[RouteResult]
    combined_path: list[str]
    total_distance_km: float
    total_time_minutes: float
    failed_stop: str | None
