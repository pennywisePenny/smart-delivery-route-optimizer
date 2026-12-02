import pytest
from core.checks import ValidationError
from core.models import Network
from services.network_service import set_closures, set_road_closed, reopen_all_roads, delete_location
from services.route_service import calculate_route
from services.workspace import Workspace


def test_route_and_closure(network):
    ws = Workspace(network)
    r = ws.select_route("A", "F", 40)
    assert r.estimated_time_minutes == 24 and ws.select_route("A", "F", 40) is r
    ws.results["comparison"] = r
    ws.replace(set_road_closed(network, "R3", True), closures=True)
    assert ws.revision == 1 and not ws.results and ws.closure_baseline is r
    assert ws.current_route.path == list("ACDF") and ws.current_route.estimated_time_minutes == 25.5
    ws.replace(set_closures(network, {"R7", "R8"}), closures=True)
    assert not ws.current_route.reachable and ws.closure_baseline.total_distance_km == 17
    assert not calculate_route(ws.network, "F", "A", 40).reachable
    ws.replace(reopen_all_roads(ws.network), closures=True)
    assert ws.current_route.total_distance_km == 16
    ws.replace(delete_location(network, "F"))
    assert ws.current_route is None and ws.active_request is None


def test_empty_route():
    with pytest.raises(ValidationError):
        calculate_route(Network(), "A", "B", 40)
