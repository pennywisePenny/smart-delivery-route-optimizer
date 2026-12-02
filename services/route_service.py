"""Compose graph operations with validation and travel-time estimates."""
from core.alternatives import alternative_route
from core.checks import finite
from core.dijkstra import dijkstra
from core.graph import WeightedGraph
from core.models import DeliveryPlan, DeliveryStop, Network, RouteResult
from core.priority_planner import plan_deliveries
from services.validation_service import validate_route_request, validate_speed


def with_duration(route: RouteResult, speed_kmh: float) -> RouteResult:
    """Attach a constant-speed estimate to reachable results."""
    validate_speed(speed_kmh)
    if route.reachable:
        minutes = route.total_distance_km / speed_kmh * 60
        finite(minutes, "Estimated time (adjust speed or road distance)")
        route.estimated_time_minutes = minutes
    return route


def calculate_route(network: Network, origin_id: str, destination_id: str, speed_kmh: float,
                    *, graph: WeightedGraph | None = None, trace: list | None = None) -> RouteResult:
    """Calculate a shortest route using the current network or its prebuilt graph."""
    validate_speed(speed_kmh)
    validate_route_request(network, origin_id, destination_id)
    graph = graph or WeightedGraph.from_network(network)
    return with_duration(dijkstra(graph, origin_id, destination_id, trace), speed_kmh)


def compare_routes(network: Network, origin_id: str, destination_id: str, speed_kmh: float,
                   *, graph: WeightedGraph | None = None) -> tuple[RouteResult, RouteResult | None]:
    """Calculate the primary and shortest distinct edge-exclusion candidate."""
    primary = calculate_route(network, origin_id, destination_id, speed_kmh, graph=graph)
    other = alternative_route(network, primary)
    return primary, with_duration(other, speed_kmh) if other else None


def calculate_delivery_plan(network: Network, origin_id: str, stops: list[DeliveryStop], speed_kmh: float,
                            *, graph: WeightedGraph | None = None) -> DeliveryPlan:
    """Plan successive legs with one graph and the same speed for every leg."""
    validate_speed(speed_kmh)
    validate_route_request(network, origin_id, origin_id)
    for stop in stops:
        validate_route_request(network, origin_id, stop.location_id)
    graph = graph or WeightedGraph.from_network(network)
    return plan_deliveries(origin_id, stops, lambda a, b: with_duration(dijkstra(graph, a, b), speed_kmh))
