import pytest
from core.checks import ValidationError
from core.graph import WeightedGraph


def test_vertex_and_bidirectional_edge():
    g = WeightedGraph()
    for v in "ABC":
        g.add_vertex(v)
    g.add_edge("A", "B", 0, "R")
    assert list(g.get_neighbors("A")) == [("B", 0, "R")]
    assert list(g.get_neighbors("B")) == [("A", 0, "R")]
    assert g.has_vertex("C") and list(g.get_neighbors("C")) == []
    assert g.get_edge_count() == 1
    for args in [("B", "A", 1, "S"), ("A", "C", 0, "R"), ("A", "A", 1, "S"),
                 ("B", "C", -1, "S"), ("X", "B", 1, "S")]:
        with pytest.raises(ValidationError):
            g.add_edge(*args)
    with pytest.raises(ValidationError):
        g.add_vertex("C")
    g.remove_vertex("A")
    assert not g.has_vertex("A") and not list(g.get_neighbors("B"))
    with pytest.raises(ValidationError):
        g.remove_edge("R")


def test_explicit_exclusion(network):
    g = WeightedGraph.from_network(network, ["R1"])
    assert g.get_edge_count() == 7
    assert all(edge[2] != "R1" for v in "AB" for edge in g.get_neighbors(v))
    assert len(network.roads) == 8
