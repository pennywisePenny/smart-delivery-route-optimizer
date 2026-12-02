"""Exercise the actual Streamlit entry point without any live tile requests."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


def app():
    return AppTest.from_file(str(APP), default_timeout=25).run()


def navigate(at, page):
    at.radio(key="navigation").set_value(page).run()
    assert not at.exception and not at.error


def click(at, label):
    next(b for b in at.button if b.label == label).click().run()
    assert not at.exception


def test_every_page_and_planning(monkeypatch, offline_streets):
    from time import time
    from services import weather_routing
    monkeypatch.setattr(weather_routing, "fetch_readings", lambda locations: {
        loc.id: weather_routing.Reading(0, int(time())) for loc in locations})
    at = app()
    for name in at.radio(key="navigation").options:
        navigate(at, name)
    navigate(at, "Dashboard")
    click(at, "Calculate route")
    assert at.title[0].value == "Route planner"
    click(at, "Calculate route")
    assert at.metric[0].value == "16 km"
    navigate(at, "Road Closures")
    at.multiselect[0].set_value(["R3"]).run()
    click(at, "Apply closures")
    assert at.session_state["workspace"].current_route.total_distance_km == 17
    at.multiselect[0].set_value(["R7", "R8"]).run()
    click(at, "Apply closures")
    assert at.warning and not at.error
    click(at, "Reopen manually closed roads")
    navigate(at, "Route Comparison")
    click(at, "Compare routes")
    comparison = next(grid.value for grid in at.dataframe if "Extra km" in grid.value)
    assert comparison["Distance (km)"].tolist() == [16, 17]
    navigate(at, "Priority Deliveries")
    at.multiselect[0].set_value(["D", "F"]).run()
    click(at, "Generate delivery plan")
    assert at.metric[-1].value == "2 / 2"
    navigate(at, "Algorithm Explorer")
    at.checkbox[0].check().run()
    click(at, "Run Dijkstra")
    at.slider[0].set_value(2).run()
    assert "Step 2" in at.subheader[-1].value
    navigate(at, "Route Planner")
    click(at, "Clear route")
    assert at.session_state["workspace"].current_route is None


def test_forms_and_session_replacement():
    at = app()
    navigate(at, "Manage Locations")
    click(at, "Save location")
    assert "required" in at.error[0].value
    at.text_input[0].set_value("West depot")
    click(at, "Save location")
    ws = at.session_state["workspace"]
    assert len(ws.network.locations) == 7
    new_id = next(v.id for v in ws.network.locations.values() if v.name == "West depot")
    at.radio(key="location_mode").set_value("Edit location").run()
    at.selectbox[0].set_value(new_id).run()
    at.text_input[0].set_value("West terminal")
    click(at, "Save location")
    assert ws.network.locations[new_id].name == "West terminal"
    navigate(at, "Manage Roads")
    at.selectbox[1].set_value(new_id).run()
    at.number_input[0].set_value(1.0).run()
    click(at, "Save road")
    new_road = next(r.id for r in ws.network.roads.values() if new_id == r.destination_id)
    at.radio(key="road_mode").set_value("Edit road").run()
    at.selectbox[0].set_value(new_road).run()
    at.number_input[0].set_value(2.5)
    click(at, "Save road")
    assert ws.network.roads[new_road].distance_km == 2.5
    at.radio(key="road_mode").set_value("Delete road").run()
    at.selectbox[0].set_value(new_road).run()
    at.checkbox[0].check().run()
    click(at, "Delete road")
    assert new_road not in ws.network.roads
    navigate(at, "Manage Locations")
    at.radio(key="location_mode").set_value("Delete location").run()
    at.selectbox[0].set_value(new_id).run()
    at.checkbox[0].check().run()
    click(at, "Delete location")
    assert new_id not in ws.network.locations
    navigate(at, "Settings and Data")
    at.number_input[0].set_value(55.0)
    at.checkbox[0].uncheck()
    click(at, "Save preferences")
    assert at.session_state["default_speed"] == 55 and not at.session_state["basemap"]
    click(at, "Reset network")
    click(at, "Reset to empty network")
    assert not ws.network.locations
    click(at, "Load sample network")
    at.button(key="confirm_replace").click().run()
    assert len(ws.network.roads) == 8


def test_fetch_review_edit_and_save(monkeypatch):
    from core.checks import ValidationError
    from services.route_service import calculate_route
    from services.storage_service import export_network, import_network
    from views import roads

    calls = []

    def lookup(a, b):
        calls.append((a.id, b.id))
        return 8.3214

    monkeypatch.setattr(roads, "fetch_driving_distance", lookup)
    at = app()
    navigate(at, "Manage Roads")
    ws = at.session_state["workspace"]
    assert not calls and at.number_input[0].value is None
    click(at, "Fetch driving distance")
    assert calls == [("A", "D")] and len(ws.network.roads) == 8
    assert at.number_input[0].value == 8.3214
    at.selectbox[1].set_value("E").run()
    assert at.number_input[0].value is None
    assert next(b for b in at.button if b.label == "Save road").disabled
    click(at, "Fetch driving distance")
    click(at, "Save road")
    added = next(r for r in ws.network.roads.values() if (r.source_id, r.destination_id) == ("A", "E"))
    assert added.distance_km == 8.3214 and ws.revision == 1
    n = import_network(export_network(ws.network))
    assert calculate_route(n, "E", "A", 40).total_distance_km == 8.3214

    at.radio(key="road_mode").set_value("Edit road").run()
    at.selectbox[0].set_value("R1").run()
    assert at.number_input[0].value == 4
    click(at, "Fetch driving distance")
    assert at.number_input[0].value == 8.3214 and ws.network.roads["R1"].distance_km == 4

    def unavailable(*_):
        raise ValidationError("Distance service unavailable.")

    monkeypatch.setattr(roads, "fetch_driving_distance", unavailable)
    click(at, "Fetch driving distance")
    assert at.warning and at.number_input[0].value == 8.3214 and ws.revision == 1
    at.number_input[0].set_value(7.25)
    click(at, "Save road")
    assert ws.network.roads["R1"].distance_km == 7.25 and ws.revision == 2
