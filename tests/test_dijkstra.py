import pytest
from core.checks import ValidationError
from core.graph import WeightedGraph
from core.dijkstra import dijkstra


def test_sample(graph):
    r = dijkstra(graph, "A", "F")
    assert r.path == list("ABCDF") and r.road_ids == ["R1", "R3", "R5", "R7"]
    assert r.total_distance_km == 16 and r.execution_time_ms < 1000


def test_same_location(graph):
    r = dijkstra(graph, "B", "B")
    assert r.reachable and r.path == ["B"] and r.road_ids == []
    assert r.total_distance_km == r.estimated_time_minutes == 0


@pytest.mark.parametrize("a,b", [("Q", "A"), ("A", "Q")])
def test_unknown(graph, a, b):
    with pytest.raises(ValidationError):
        dijkstra(graph, a, b)


def test_empty():
    with pytest.raises(ValidationError):
        dijkstra(WeightedGraph(), "X", "Y")


def test_stale_entries_zero_cycle_and_trace():
    g = WeightedGraph()
    for v in "ABCDE":
        g.add_vertex(v)
    for i, (a, b, w) in enumerate([("A", "B", 8), ("A", "C", 1), ("C", "B", 0),
                                   ("B", "D", 10), ("B", "E", 0), ("C", "E", 0)]):
        g.add_edge(a, b, w, str(i))
    trace = []
    r = dijkstra(g, "A", "D", trace)
    assert r.path == list("ACBD") and r.total_distance_km == 11
    assert r.visited_nodes == list("ACBED")
    assert trace[1]["predecessors"]["B"] == ("C", "2")
    assert (8, "B") in trace[1]["queue"] and trace[1]["examined"]
    assert trace[0]["distances"]["D"] is None
    assert trace[-1]["vertex"] == "D"


def test_equal_distance_deterministic(graph):
    g = WeightedGraph()
    for v in "DCBA":
        g.add_vertex(v)
    for a, b in ["AC", "AB", "CD", "BD"]:
        g.add_edge(a, b, 1, a+b)
    assert dijkstra(g, "A", "D").path == list("ABD")


def test_disconnected(graph):
    graph.add_vertex("Z")
    r = dijkstra(graph, "A", "Z")
    assert not r.reachable and r.path == r.road_ids == []
    assert r.total_distance_km is None and r.estimated_time_minutes is None


def test_trace_limit(graph):
    for i in range(100):
        graph.add_vertex(str(i))
    with pytest.raises(ValidationError):
        dijkstra(graph, "A", "F", [])
