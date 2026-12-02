from dataclasses import replace
from core.models import DeliveryStop, Network
from services import map_service as maps
from services.network_service import set_closures
from services.route_service import compare_routes, calculate_delivery_plan, calculate_route


def test_map_layers_and_labels(network):
    n = set_closures(network, {"R8"})
    n.locations["B"] = replace(n.locations["B"], name="B <North> ` station")
    primary, other = compare_routes(n, "A", "F", 40)
    html = maps.create_comparison_map(n, primary, other).get_root().render()
    for expected in ["OpenStreetMap contributors", "tileerror", "Alternative route", "Closed",
                     "B &lt;North&gt; &#96; station", "Destination", "Origin"]:
        assert expected in html
    assert "#832fb2" in html and "#2664d8" in html
    plan = calculate_delivery_plan(n, "A", [DeliveryStop("F", 1, 0)], 40)
    assert "Delivery 1" in maps.create_delivery_map(n, plan).get_root().render()


def test_single_location_and_empty(network):
    r = calculate_route(network, "A", "A", 40)
    html = maps.create_route_map(network, r, basemap=False).get_root().render()
    assert "tile.openstreetmap.org" not in html and "fitBounds(" not in html
    empty = maps.create_network_map(Network(), basemap=False)
    assert empty.location == [6.96, 79.91]
