import pytest
from services.storage_service import load_sample_network
from core.graph import WeightedGraph


@pytest.fixture
def network():
    return load_sample_network()


@pytest.fixture
def graph(network):
    return WeightedGraph.from_network(network)


@pytest.fixture
def offline_streets(monkeypatch):
    """Keep UI workflow tests independent of the public street-routing service."""
    from views import street_map
    from services.street_service import StreetShape
    monkeypatch.setattr(street_map, "fetch_street_shape", lambda stops, avoid: StreetShape(stops, 12.345))
