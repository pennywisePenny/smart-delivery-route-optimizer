"""Street geometry contract, map layers, reroutes and failure recovery."""
import json
from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

from core.checks import ValidationError
from services import map_service, street_service as streets, weather_routing
from services.route_service import compare_routes
from views import street_map


@pytest.fixture
def responder(monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = json.dumps({"code": "Ok", "routes": [{"distance": 1234.5, "legs": [{}, {}],
        "geometry": {"type": "LineString", "coordinates": [[80, 6], [80.2, 6.1], [81, 7]]}}]}).encode()
    calls = []
    def post(url, **kwargs):
        calls.append((url, kwargs))
        return response
    monkeypatch.setattr(streets.requests, "post", post)
    monkeypatch.setattr(streets, "_pace_request", lambda: None)
    return response, calls


STOPS = ((6, 80), (6.1, 80.2), (7, 81))


def test_shortest_driving_contract(responder):
    result = streets.fetch_street_shape(STOPS, ((5, 79),))
    assert result.points == STOPS and result.distance_km == 1.2345
    _, calls = responder
    payload = calls[0][1]["json"]
    assert payload["costing"] == "auto" and payload["costing_options"]["auto"] == {
        "shortest": True, "disable_hierarchy_pruning": True}
    assert [(p["lat"], p["lon"]) for p in payload["locations"]] == list(STOPS)
    assert payload["exclude_locations"] == [{"lat": 5, "lon": 79}]
    assert payload["shape_format"] == "geojson"


@pytest.mark.parametrize("status,body", [(429, ""), (400, ""), (503, ""), (200, "bad json"),
    (200, '{"code":"NoRoute"}'), (200, '{"code":"Ok","routes":[]}'),
    (200, '{"code":"Ok","routes":[{"legs":[{},{}],"geometry":{"type":"LineString","coordinates":[[0,100],[1,1]]}}]}'),
    (200, '{"code":"Ok","routes":[{"legs":[],"geometry":{"type":"LineString","coordinates":[[0,1],[1,1]]}}]}')])
def test_failed_street_lookup(responder, status, body):
    response, _ = responder
    response.status_code, response._content = status, body.encode()
    with pytest.raises(ValidationError):
        streets.fetch_street_shape(STOPS, ())


def test_reject_empty_and_pace(monkeypatch):
    with pytest.raises(ValidationError):
        streets.fetch_street_shape((), ())
    delays = []
    monkeypatch.setattr(streets, "_last_start", 9.4)
    monkeypatch.setattr(streets, "monotonic", lambda: 10)
    monkeypatch.setattr(streets, "sleep", delays.append)
    streets._pace_request()
    assert delays == [pytest.approx(0.4)]


def test_map_uses_street_bends_and_no_fabricated_route(network):
    primary, other = compare_routes(network, "A", "F", 40)
    points = ((6.9271, 79.8612), (6.95321, 79.89234), (7.001, 79.951))
    shape = streets.StreetShape(points, 20.1)
    m = map_service.create_comparison_map(network, primary, other, street_shapes=(shape, None))
    layers = {x.layer_name: x for x in m._children.values() if hasattr(x, "layer_name")}
    line = next(iter(layers["Selected route"]._children.values()))
    assert line.locations == [list(p) for p in points]
    assert not layers["Graph connections"].show and "Alternative route" not in layers
    assert "79.89234" in m.get_root().render()


def test_app_detour_retries_and_reuses_shapes(monkeypatch, network):
    calls = []
    def fetch(stops, avoid):
        calls.append((stops, avoid))
        if len(calls) == 1:
            raise ValidationError("Street geometry unavailable")
        return streets.StreetShape(stops, 18.123)
    monkeypatch.setattr(street_map, "fetch_street_shape", fetch)
    monkeypatch.setattr(weather_routing, "fetch_readings", lambda locations: {
        loc.id: weather_routing.Reading(95 if loc.id == "B" else 0, 1800000000) for loc in locations})
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=25).run()
    at.radio(key="navigation").set_value("Route Planner").run()
    def click(label):
        next(b for b in at.button if b.label == label).click().run()
        assert not at.error and not at.exception
    click("Calculate route")
    assert at.metric[0].value == "17 km" and any("geometry unavailable" in x.value for x in at.warning)
    click("Retry street map · Selected route")
    def coords(v):
        loc = network.locations[v]
        return (loc.latitude, loc.longitude)
    assert calls[-1] == (tuple(coords(v) for v in "ACDF"), (coords("B"),))
    assert any("18.12 km" in c.value for c in at.caption)
    at.radio(key="map_mode_route").set_value("Graph connections").run()
    at.radio(key="map_mode_route").set_value("Driving streets").run()
    assert len(calls) == 2


def test_long_itinerary_loads_only_selected_section(monkeypatch):
    calls = []
    def fetch(stops, avoid):
        calls.append(stops)
        return streets.StreetShape(stops, len(stops) - 1)
    monkeypatch.setattr(street_map, "fetch_street_shape", fetch)
    at = AppTest.from_string("""
from types import SimpleNamespace
import streamlit as st
from core.models import Location, Network
from views.street_map import street_paths
locations = {str(i): Location(str(i), f"Stop {i}", 6.0+i/100, 80.0, "Customer") for i in range(25)}
ws = SimpleNamespace(network=Network(locations, {}), checked_ids=set(), results=st.session_state.setdefault("cache", {}),
                     revision=0)
street_paths(ws, "delivery", [SimpleNamespace(combined_path=list(locations))])
""").run()
    assert not at.exception and len(calls[0]) == 20
    at.selectbox[0].set_value(19).run()
    assert not at.exception and len(calls[1]) == 6 and calls[1][0] == calls[0][-1]
    assert any("shown section" in c.value for c in at.caption)
