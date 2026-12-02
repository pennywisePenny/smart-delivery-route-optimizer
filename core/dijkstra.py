"""Manual shortest paths with an optional trace of actual heap and relaxation events."""
import heapq
import math
from time import perf_counter
from core.checks import ValidationError
from core.graph import WeightedGraph
from core.models import RouteResult
from settings import MAX_TRACE_VERTICES

UNREACHABLE = "No available route exists between the selected locations under the current road conditions."


def dijkstra(graph: WeightedGraph, origin_id: str, destination_id: str,
             trace: list[dict] | None = None) -> RouteResult:
    """Settle vertices in increasing (distance, vertex ID) order and reconstruct the path."""
    start = perf_counter()
    if not graph.has_vertex(origin_id) or not graph.has_vertex(destination_id):
        raise ValidationError("Select an existing origin and destination.")
    distances = dict.fromkeys(graph.get_vertices(), math.inf)
    if trace is not None and len(distances) > MAX_TRACE_VERTICES:
        raise ValidationError(f"Detailed tracing supports up to {MAX_TRACE_VERTICES} locations.")
    distances[origin_id] = 0.0
    predecessor: dict[str, tuple[str, str]] = {}
    queue = [(0.0, origin_id)]
    visited = []
    while queue:
        current, vertex = heapq.heappop(queue)
        if current > distances[vertex]:
            continue
        visited.append(vertex)
        examined = []
        if vertex != destination_id:
            for neighbor, weight, road in graph.get_neighbors(vertex):
                candidate = current + weight
                previous = distances[neighbor]
                improved = candidate < previous
                if improved:
                    distances[neighbor] = candidate
                    predecessor[neighbor] = (vertex, road)
                    heapq.heappush(queue, (candidate, neighbor))
                if trace is not None:
                    examined.append({"Neighbor": neighbor, "Road": road, "Candidate km": candidate,
                                     "Previous km": None if math.isinf(previous) else previous,
                                     "Relaxed": improved})
        if trace is not None:
            trace.append({"vertex": vertex, "distance": current, "examined": examined,
                          "distances": {v: d if math.isfinite(d) else None for v, d in distances.items()},
                          "predecessors": predecessor.copy(), "queue": sorted(queue)})
        if vertex == destination_id:
            break

    path, roads = [], []
    reachable = math.isfinite(distances[destination_id])
    if reachable:
        vertex = destination_id
        path.append(vertex)
        while vertex != origin_id:
            vertex, road = predecessor[vertex]
            roads.append(road)
            path.append(vertex)
        path.reverse()
        roads.reverse()
    return RouteResult(reachable, path, roads, distances[destination_id] if reachable else None,
                       0.0 if origin_id == destination_id else None, visited,
                       (perf_counter() - start) * 1000, "Route available." if reachable else UNREACHABLE)
