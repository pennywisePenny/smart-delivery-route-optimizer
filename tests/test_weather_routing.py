"""Verify weather decisions from API response through the effective network and UI."""
from dataclasses import replace
from time import time
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from core.checks import ValidationError
from core.models import DeliveryStop
from services import weather_routing as weather
from services.network_service import add_location, set_closures, update_location
from services.route_service import calculate_delivery_plan, compare_routes
from services.storage_service import export_network, import_network
from services.weather_service import CONDITIONS
from services.workspace import Workspace
from views.common import road_status


@pytest.fixture
def conditions(monkeypatch):
    codes, batches = {}, []

    def respond(params):
        lats = params["latitude"].split(",")
        batches.append(lats)
        rows = []
        for i, lat in enumerate(lats):
            rows.append({"location_id": i, "current": {"weather_code": codes.get(float(lat), 0),
                                                       "time": int(time())}})
        return list(reversed(rows)) if len(rows) > 1 else rows[0]

    monkeypatch.setattr(weather, "request_weather", respond)
    return codes, batches


@pytest.mark.parametrize("code", sorted(CONDITIONS))
def test_every_wmo_code(code):
    reading = weather._reading({"current": {"weather_code": code, "time": 2000}}, 2100)
    assert reading.blocked == (code not in {0, 1, 2, 3})
    assert reading.code == code and not reading.issue


@pytest.mark.parametrize("current", [None, {}, {"weather_code": 0, "time": 1},
                                     {"weather_code": 0, "time": 20000}, {"weather_code": True},
                                     {"weather_code": 500, "time": 10000}, {"weather_code": None}])
def test_unknown_stale_future_conditions_hold(current):
    result = weather._reading({"current": current}, 10000)
    assert result.issue and result.blocked


@pytest.mark.parametrize("payload", [[], [False, False], [{"location_id": 0}, {"location_id": 0}]])
def test_invalid_batch_holds_locations(network, monkeypatch, payload):
    monkeypatch.setattr(weather, "request_weather", lambda params: payload)
    readings = weather.fetch_readings([network.locations["A"], network.locations["B"]])
    assert set(readings) == {"A", "B"} and all(r.blocked and r.issue for r in readings.values())


def test_partial_batch_outage(network, monkeypatch):
    def respond(params):
        if params["latitude"] != str(network.locations["A"].latitude):
            raise ValidationError("Weather service unavailable")
        return {"current": {"time": int(time()), "weather_code": 0}}

    monkeypatch.setattr(weather, "BATCH_SIZE", 1)
    monkeypatch.setattr(weather, "request_weather", respond)
    result = weather.fetch_readings(list(network.locations.values()))
    assert not result["A"].blocked and all(result[v].issue for v in "BCDEF")


def test_detours_destination_and_manual_closures(network, conditions):
    codes, batches = conditions
    network = add_location(network, replace(network.locations["F"], id="Z", name="Isolated depot", latitude=8.0))
    ws = Workspace(network)
    codes[network.locations["B"].latitude] = 95
    ws.assess_weather("A", ["F"])
    assert len(batches[-1]) == 6 and "Z" not in ws.readings
    assert ws.select_route("A", "F", 40).path == list("ACDF")
    assert ws.current_route.total_distance_km == 17
    manual = set_closures(network, {"R1"})
    ws.replace(manual, closures=True)
    assert road_status(manual.roads["R1"], ws.readings) == "Closed · Manual + Weather"
    primary, other = compare_routes(ws.effective_network, "A", "F", 40, graph=ws.graph)
    assert "B" not in primary.path and (other is None or "B" not in other.path)
    assert import_network(export_network(ws.network)) == manual
    codes[network.locations["F"].latitude] = 99
    ws.assess_weather("A", ["F"])
    assert not ws.current_route.reachable
    assert all(ws.effective_network.roads[r].is_closed for r in ("R7", "R8"))
    assert all(not ws.network.roads[r].is_closed for r in ("R7", "R8"))
    plan = calculate_delivery_plan(ws.effective_network, "A", [DeliveryStop("C", 1, 0), DeliveryStop("F", 2, 1)], 40)
    assert plan.completed_stops == ["C"] and plan.failed_stop == "F"
    codes.clear()
    ws.assess_weather("A", ["F"])
    assert ws.current_route.reachable and ws.effective_network == manual
    ws.assess_weather("Z", ["F"])
    assert len(batches[-1]) == 2 and ws.current_route is None


def test_detour_also_affected_and_endpoint_hold(network, conditions):
    codes, _ = conditions
    ws = Workspace(network)
    codes[network.locations["C"].latitude] = 65
    ws.assess_weather("A", ["F"])
    assert ws.select_route("A", "F", 40).path == list("ABEF")
    codes[network.locations["E"].latitude] = 48
    ws.assess_weather("A", ["F"])
    assert not ws.current_route.reachable
    codes.clear()
    codes[network.locations["A"].latitude] = None
    ws.assess_weather("A", ["F"])
    assert not ws.current_route.reachable and ws.readings["A"].issue
    ws.set_weather_enabled(False)
    ws.assess_weather("A", ["F"])
    assert ws.select_route("A", "F", 40).total_distance_km == 16 and not ws.readings
    ws.set_weather_enabled(True)
    assert ws.current_route is None


def test_edits_and_short_reuse(network, conditions):
    codes, batches = conditions
    ws = Workspace(network)
    codes[network.locations["C"].latitude] = 71
    ws.assess_weather("A", ["F"])
    ws.assess_weather("A", ["F"], refresh=False)
    assert len(batches) == 1
    ws.replace(update_location(network, "B", {"name": "Renamed"}))
    assert ws.effective_network.roads["R5"].is_closed
    ws.replace(update_location(ws.network, "C", {"latitude": 5.20}))
    assert "C" not in ws.readings and not ws.checked_ids
    ws.assess_weather("A", ["F"], refresh=False)
    assert not ws.effective_network.roads["R5"].is_closed


def test_real_view_reroutes_and_recovers(network, conditions, monkeypatch, offline_streets):
    codes, _ = conditions
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
    at.radio(key="navigation").set_value("Route Planner").run()
    def calculate():
        next(b for b in at.button if b.label == "Calculate route").click().run()
        assert not at.exception and not at.error

    codes[network.locations["B"].latitude] = 95
    calculate()
    assert at.metric[0].value == "17 km" and any("Weather detour" in x.value for x in at.info)
    codes[network.locations["F"].latitude] = 82
    calculate()
    assert not at.metric and any("Kadawatha" in x.value for x in at.warning)
    def offline(params):
        raise ValidationError("Weather is unavailable.")
    monkeypatch.setattr(weather, "request_weather", offline)
    calculate()
    assert not at.metric and any("On hold" in x.value for x in at.warning)


def test_weather_in_comparison_delivery_and_manual_views(network, conditions, offline_streets):
    codes, _ = conditions
    codes[network.locations["B"].latitude] = 65
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()
    at.radio(key="navigation").set_value("Route Comparison").run()
    next(b for b in at.button if b.label == "Compare routes").click().run()
    rows = next(grid.value for grid in at.dataframe if "Extra km" in grid.value)
    assert rows["Distance (km)"].tolist() == [17, 28]
    assert not rows["Sequence"].str.contains("Peliyagoda").any()
    at.radio(key="navigation").set_value("Road Closures").run()
    roads = next(grid.value for grid in at.dataframe if "Road" in grid.value)
    assert set(roads[roads.Status == "Closed · Weather"].Road) == {"R1", "R3", "R4"}
    at.multiselect[0].set_value(["R3"]).run()
    next(b for b in at.button if b.label == "Apply closures").click().run()
    codes.clear()
    next(b for b in at.button if b.label == "Refresh road weather").click().run()
    ws = at.session_state["workspace"]
    assert ws.effective_network.roads["R3"].is_closed and not ws.effective_network.roads["R1"].is_closed
    codes[network.locations["F"].latitude] = 99
    at.radio(key="navigation").set_value("Priority Deliveries").run()
    at.multiselect[0].set_value(["C", "F"]).run()
    next(b for b in at.button if b.label == "Generate delivery plan").click().run()
    assert not at.exception and not at.error and at.metric[-1].value == "1 / 2"


def test_invalid_json_becomes_hold(network, monkeypatch):
    import requests
    response = requests.Response()
    response.status_code = 200
    response._content = b"not JSON"
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: response)
    ws = Workspace(network)
    ws.assess_weather("A", ["F"])
    assert not ws.select_route("A", "F", 40).reachable
    assert all("unreadable" in r.issue for r in ws.readings.values())
