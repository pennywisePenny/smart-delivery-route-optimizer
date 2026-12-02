from dataclasses import replace
import pytest
from core.checks import ValidationError, finite
from services.validation_service import validate_network, validate_location, validate_road, validate_speed
from services.network_service import add_location, add_road


@pytest.mark.parametrize("changes", [{"latitude": -91}, {"longitude": 181}, {"latitude": float("nan")},
                                     {"longitude": False}, {"name": " "}, {"name": "x"*101},
                                     {"location_type": "Depot"}, {"id": "x y"}])
def test_location(network, changes):
    with pytest.raises(ValidationError):
        validate_location(replace(network.locations["A"], **changes))


@pytest.mark.parametrize("changes", [{"distance_km": -1}, {"distance_km": float("inf")},
                                     {"distance_km": float("nan")}, {"source_id": "Z"},
                                     {"destination_id": "A"}, {"is_closed": 1}])
def test_road(network, changes):
    with pytest.raises(ValidationError):
        validate_road(replace(network.roads["R1"], **changes), network)


@pytest.mark.parametrize("value", [0, -1, False, float("inf"), "40"])
def test_speed(value):
    with pytest.raises(ValidationError):
        validate_speed(value)


def test_duplicates(network):
    with pytest.raises(ValidationError):
        add_location(network, replace(network.locations["A"], id="AA", name=" colombo WAREHOUSE "))
    with pytest.raises(ValidationError):
        add_road(network, replace(network.roads["R1"], id="RR", source_id="B", destination_id="A"))


def test_limits(network, monkeypatch):
    monkeypatch.setattr("services.validation_service.MAX_LOCATIONS", 1)
    with pytest.raises(ValidationError):
        validate_network(network)


def test_large_integer():
    with pytest.raises(ValidationError):
        finite(10**400, "Distance")


@pytest.mark.parametrize("collection,key", [("roads", "R1"), ("locations", "A")])
def test_mismatched_keys(network, collection, key):
    values = getattr(network, collection)
    values["wrong"] = values.pop(key)
    with pytest.raises(ValidationError):
        validate_network(network)
