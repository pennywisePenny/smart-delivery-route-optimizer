import pytest
from core.checks import ValidationError
from core.models import DeliveryStop
from services.network_service import set_closures
from services.route_service import calculate_delivery_plan


def test_priority_order_leg_totals(network):
    stops = [DeliveryStop(v, p, i) for i, (v, p) in enumerate([("B", 3), ("D", 1), ("E", 1), ("C", 2)])]
    p = calculate_delivery_plan(network, "A", stops, 40)
    assert p.completed and p.completed_stops == p.ordered_stops == list("DECB")
    assert p.remaining_stops == [] and p.failed_stop is None
    assert p.legs[0].path == list("ABCD")  # Passing B and C does not deliver early.
    assert p.combined_path == ["A"] + [v for leg in p.legs for v in leg.path[1:]]
    assert p.total_time_minutes == p.total_distance_km * 1.5


def test_partial(network):
    n = set_closures(network, {"R7", "R8"})
    p = calculate_delivery_plan(n, "A", [DeliveryStop(v, 1, i) for i, v in enumerate("BFC")], 40)
    assert not p.completed and p.failed_stop == "F" and p.remaining_stops == ["F", "C"]
    assert p.completed_stops == ["B"] and p.combined_path == ["A", "B"] and p.total_distance_km == 4


@pytest.mark.parametrize("items", [[], [("B", 4, 0)], [("B", True, 0)], [("Z", 1, 0)], [("A", 1, 0)],
                                   [("C", 1, -1)], [("C", 1, 0), ("C", 2, 1)], [("B", 1, 0)] * 51])
def test_bad_stops(network, items):
    with pytest.raises(ValidationError):
        calculate_delivery_plan(network, "A", [DeliveryStop(*args) for args in items], 40)
