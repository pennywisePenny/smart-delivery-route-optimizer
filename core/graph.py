"""An undirected adjacency list with indexes for road identity and endpoint pairs."""
from collections.abc import Collection, Iterator
from core.checks import ValidationError, identifier, weight as validate_weight
from core.models import Network


class WeightedGraph:
    """Each neighbor maps to its distance and road ID in insertion order."""

    def __init__(self):
        self._adj: dict[str, dict[str, tuple[float, str]]] = {}
        self._roads: dict[str, tuple[str, str]] = {}

    def add_vertex(self, vertex_id: str) -> None:
        """Insert a new isolated vertex."""
        identifier(vertex_id)
        if vertex_id in self._adj:
            raise ValidationError("Location ID already exists.")
        self._adj[vertex_id] = {}

    def remove_vertex(self, vertex_id: str) -> None:
        """Remove a vertex and both directions of every incident road."""
        self._require(vertex_id)
        for _, road_id in list(self._adj[vertex_id].values()):
            self.remove_edge(road_id)
        del self._adj[vertex_id]

    def _require(self, vertex_id: str) -> None:
        if not self.has_vertex(vertex_id):
            raise ValidationError("Choose an existing location.")

    def add_edge(self, source: str, destination: str, weight: float, road_id: str) -> None:
        """Insert both adjacency entries after validating the entire edge."""
        self._require(source)
        self._require(destination)
        identifier(road_id)
        validate_weight(weight)
        if source == destination or destination in self._adj[source] or road_id in self._roads:
            raise ValidationError("Road IDs and endpoint pairs must be unique. Self-loops are invalid.")
        self._adj[source][destination] = self._adj[destination][source] = (weight, road_id)
        self._roads[road_id] = (source, destination)

    def remove_edge(self, road_id: str) -> None:
        """Delete a bidirectional road by ID."""
        if road_id not in self._roads:
            raise ValidationError("Choose an existing road.")
        source, destination = self._roads.pop(road_id)
        del self._adj[source][destination], self._adj[destination][source]

    def get_neighbors(self, vertex_id: str) -> Iterator[tuple[str, float, str]]:
        """Iterate through a vertex's neighbors without copying the adjacency list."""
        self._require(vertex_id)
        return ((v, distance, road) for v, (distance, road) in self._adj[vertex_id].items())

    def has_vertex(self, vertex_id: str) -> bool:
        """Check membership in constant expected time."""
        return vertex_id in self._adj

    def get_vertices(self) -> tuple[str, ...]:
        """Return all vertices, including isolated ones."""
        return tuple(self._adj)

    def get_edge_count(self) -> int:
        """Count each undirected edge once."""
        return len(self._roads)

    @classmethod
    def from_network(cls, network: Network, excluded_road_ids: Collection[str] | None = None):
        """Construct an independent graph from open and permitted roads."""
        graph = cls()
        blocked = set(excluded_road_ids or ())
        for vertex in network.locations:
            graph.add_vertex(vertex)
        for road in network.roads.values():
            validate_weight(road.distance_km)
            if not road.is_closed and road.id not in blocked:
                graph.add_edge(road.source_id, road.destination_id, road.distance_km, road.id)
        return graph
