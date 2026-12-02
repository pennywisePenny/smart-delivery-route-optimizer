from dataclasses import replace
import pytest
from core.checks import ValidationError
from core.models import Road
from services import network_service as svc


def test_location_edits(network):
    loc = replace(network.locations["F"], id="G", name="New depot")
    n = svc.add_location(network, loc)
    n = svc.update_location(n, "G", {"name": "South depot"})
    n = svc.add_road(n, Road("R9", "A", "G", 0))
    assert n.locations["G"].name == "South depot" and "G" not in network.locations
    n = svc.delete_location(n, "A")
    assert {"R1", "R2", "R9"}.isdisjoint(n.roads)
    assert "A" not in n.locations


def test_roads(network):
    n = svc.update_road(network, "R1", {"distance_km": 12})
    assert n.roads["R1"].distance_km == 12 and network.roads["R1"].distance_km == 4
    assert "R1" not in svc.delete_road(n, "R1").roads


def test_rejected_changes(network):
    cases = [(svc.add_location, network.locations["A"]), (svc.add_road, network.roads["R1"]),
             (svc.delete_location, "unknown"), (svc.delete_road, "unknown"),
             (svc.update_location, "A", {"id": "Z"}), (svc.update_road, "R1", {"id": "Q"}),
             (svc.set_closures, {"missing"})]
    for func, *args in cases:
        with pytest.raises(ValidationError):
            func(network, *args)
