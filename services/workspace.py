"""Per-session revision tracking, graph reuse and immediate closure recalculation."""
from dataclasses import dataclass, field
from time import time
from core.graph import WeightedGraph
from core.models import Network, RouteResult
from services.route_service import calculate_route
from services import weather_routing


@dataclass
class Workspace:
    network: Network
    revision: int = 0
    graph: WeightedGraph = field(init=False)
    active_request: tuple[str, str, float] | None = None
    current_route: RouteResult | None = None
    closure_baseline: RouteResult | None = None
    results: dict = field(default_factory=dict)
    weather_enabled: bool = True
    readings: dict[str, weather_routing.Reading] = field(default_factory=dict)
    checked_at: float = 0
    checked_ids: set[str] = field(default_factory=set)
    effective_network: Network = field(init=False)

    def __post_init__(self):
        self._rebuild()

    def _rebuild(self):
        self.effective_network = weather_routing.apply_restrictions(self.network, self.readings)
        self.graph = WeightedGraph.from_network(self.effective_network)

    def set_weather_enabled(self, enabled: bool) -> None:
        """Switch planning modes and discard decisions made in the previous mode."""
        if enabled != self.weather_enabled:
            self.weather_enabled = enabled
            self.replace(self.network, reset_weather=True)

    def assess_weather(self, origin: str, destinations: list[str], *, refresh: bool = True) -> None:
        """Install one consistent snapshot covering endpoints and all potential detours."""
        if not self.weather_enabled:
            return
        locations = weather_routing.route_locations(self.network, origin, destinations)
        ids = {p.id for p in locations}
        if not refresh and ids == self.checked_ids and time() - self.checked_at < 300:
            now = time()
            cached = (self.readings[v] for v in ids)
            if all(r.valid_at is None or now - r.valid_at <= weather_routing.MAX_AGE_SECONDS
                   for r in cached):
                return
        readings = weather_routing.fetch_readings(locations)
        self.readings.update(readings)
        self.checked_ids = ids
        self.checked_at = time()
        self._rebuild()
        if self.active_request and self.active_request[0] == origin and self.active_request[1] in ids:
            self.closure_baseline = self.current_route
            self.current_route = calculate_route(self.effective_network, *self.active_request, graph=self.graph)
        else:
            self.clear_route()
        for key in ("map", "comparison", "plan", "explore"):
            self.results.pop(key, None)

    def select_route(self, origin: str, destination: str, speed: float) -> RouteResult:
        """Remember the active route and its inputs for closure simulation."""
        request = (origin, destination, speed)
        if self.active_request != request or self.current_route is None:
            route = calculate_route(self.network, *request, graph=self.graph)
            self.active_request, self.current_route, self.closure_baseline = request, route, None
        return self.current_route

    def clear_route(self) -> None:
        """Clear all associated route selections and comparison baselines."""
        self.active_request = self.current_route = self.closure_baseline = None

    def replace(self, network: Network, *, closures: bool = False, reset_weather: bool = False) -> None:
        """Commit a revision and invalidate derived state atomically."""
        readings = {} if reset_weather else {
            v: reading for v, reading in self.readings.items()
            if v in network.locations and (self.network.locations[v].latitude, self.network.locations[v].longitude)
            == (network.locations[v].latitude, network.locations[v].longitude)
        }
        effective = weather_routing.apply_restrictions(network, readings)
        graph = WeightedGraph.from_network(effective)
        previous = self.current_route
        updated = None
        if closures and self.active_request:
            updated = calculate_route(network, *self.active_request, graph=graph)
        self.network, self.graph, self.effective_network = network, graph, effective
        self.readings = readings
        if not closures:
            self.checked_at = 0
            self.checked_ids.clear()
        self.revision += 1
        self.results.clear()
        if closures:
            self.closure_baseline, self.current_route = previous, updated
        else:
            self.clear_route()
