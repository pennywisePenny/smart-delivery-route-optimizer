from services.route_service import compare_routes
from services.network_service import set_closures
from services.storage_service import export_network


def test_compare(network):
    before = export_network(network)
    p, a = compare_routes(network, "A", "F", 40)
    assert p.total_distance_km == 16 and a.total_distance_km == 17
    assert a.path == list("ACDF") and a.estimated_time_minutes == 25.5
    assert export_network(network) == before


def test_existing_closures(network):
    n = set_closures(network, {"R2", "R8", "R4", "R6"})
    p, a = compare_routes(n, "A", "F", 40)
    assert p.total_distance_km == 16 and a is None
    assert compare_routes(n, "A", "A", 40)[1] is None
