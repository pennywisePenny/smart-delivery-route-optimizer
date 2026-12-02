"""Find a distinct feasible route by excluding one primary road at a time."""
from core.graph import WeightedGraph
from core.dijkstra import dijkstra
from core.models import Network, RouteResult


def alternative_route(network: Network, primary: RouteResult) -> RouteResult | None:
    """Return the best candidate ordered by distance and then by path IDs."""
    candidates = {}
    for road_id in primary.road_ids:
        graph = WeightedGraph.from_network(network, {road_id})
        candidate = dijkstra(graph, primary.path[0], primary.path[-1])
        if candidate.reachable and candidate.path != primary.path:
            candidates[tuple(candidate.path)] = candidate
    return min(candidates.values(), key=lambda route: (route.total_distance_km, route.path),
               default=None)
