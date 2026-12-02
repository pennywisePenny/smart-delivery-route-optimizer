"""Folium presentation of configured graph connections, independent of routing."""
from html import escape
import folium
from branca.element import MacroElement, Template
from core.models import DeliveryPlan, Network, RouteResult
from settings import TILE_URL, TILE_ATTRIBUTION

COLORS = {"Warehouse": "#203f60", "Customer": "#16877e", "Junction": "#b36a18"}
SYMBOLS = {"Warehouse": "W", "Customer": "C", "Junction": "J"}


def _safe_label(text: str) -> str:
    # Folium may embed popup HTML inside JavaScript template literals.
    return escape(text).replace("\\", "&#92;").replace("`", "&#96;").replace("$", "&#36;")


class _MapNotice(MacroElement):
    """Show a local notice only if a visible tile request fails."""
    _template = Template("""{% macro script(this, kwargs) %}
    {{ this.tile.get_name() }}.once('tileerror', function () {
      var notice = L.control({position: 'topleft'});
      notice.onAdd = function () {
        var el = L.DomUtil.create('div', 'leaflet-bar');
        el.style.cssText = 'background:white;padding:6px;font:12px sans-serif';
        el.textContent = 'Some basemap tiles are unavailable.';
        return el;
      };
      notice.addTo({{ this._parent.get_name() }});
    });
    {% endmacro %}""")

    def __init__(self, tile):
        super().__init__()
        self.tile = tile


def _map(network: Network, path=(), alternative=(), scheduled=(), basemap=True, street_shapes=None):
    def coords(vertex):
        loc = network.locations[vertex]
        return (loc.latitude, loc.longitude)

    focus = list(dict.fromkeys([*path, *alternative])) or list(network.locations)
    center = coords(focus[0]) if focus else (6.96, 79.91)
    result = folium.Map(location=center, tiles=None, zoom_start=13, control_scale=True)
    if basemap:
        tile = folium.TileLayer(TILE_URL, name="Geographical basemap", attr=TILE_ATTRIBUTION)
        tile.add_to(result)
        _MapNotice(tile).add_to(result)

    roads = folium.FeatureGroup(name="Graph connections", show=street_shapes is None).add_to(result)
    closures = folium.FeatureGroup(name="Closed graph connections").add_to(result)
    for road in network.roads.values():
        status = "Closed" if road.is_closed else "Open"
        folium.PolyLine([coords(road.source_id), coords(road.destination_id)],
                        color="#c94745" if road.is_closed else "#8491a3",
                        weight=4 if road.is_closed else 3, opacity=0.9,
                        dash_array="8 7" if road.is_closed else None,
                        tooltip=f"{road.id} · {road.distance_km:g} km · {status}").add_to(closures if road.is_closed else roads)
    street_bounds = []
    for index, (nodes, label, color, width, dash) in enumerate((
        (path, "Selected route", "#2664d8", 7, None),
        (alternative, "Alternative route", "#832fb2", 4, "7 9"),
    )):
        if len(nodes) > 1:
            if street_shapes is None:
                line = [coords(v) for v in nodes]
            else:
                shape = street_shapes[index]
                if shape is None:
                    continue
                line = shape.points
                street_bounds.extend(line)
            layer = folium.FeatureGroup(name=label).add_to(result)
            folium.PolyLine(line, color=color, weight=width,
                            opacity=0.95, dash_array=dash, tooltip=label).add_to(layer)

    markers = folium.FeatureGroup(name="Locations").add_to(result)
    schedule = {v: i for i, v in enumerate(scheduled, 1)}
    for v, loc in network.locations.items():
        role = loc.location_type
        color, symbol = COLORS[role], SYMBOLS[role]
        if path and v in path:
            color, symbol = "#2664d8", "•"
            if v == path[0]:
                color, symbol, role = "#167344", "S", "Origin"
            elif v == path[-1]:
                color, symbol, role = "#bb403e", "F", "Destination"
        if v in schedule:
            symbol, role = str(schedule[v]), f"Delivery {schedule[v]}"
        name = _safe_label(loc.name)
        html = (f'<div style="background:{color};border:2px solid white;border-radius:50%;'
                f'width:28px;height:28px;box-shadow:0 1px 4px #526070;color:white;text-align:center;'
                f'font:bold 13px/24px sans-serif">{symbol}</div>')
        icon = folium.DivIcon(html=html, icon_size=(28, 28), icon_anchor=(14, 14))
        folium.Marker(coords(v), icon=icon, tooltip=f"{name} · {role}",
                      popup=f"<strong>{name}</strong><br>{loc.id} · {loc.location_type}<br>"
                            f"{loc.latitude:.4f}, {loc.longitude:.4f}").add_to(markers)
    if len(focus) > 1:
        points = street_bounds or [coords(v) for v in focus]
        lats, lons = zip(*points)
        bounds = [(min(lats), min(lons)), (max(lats), max(lons))]
        result.fit_bounds(bounds, padding=(32, 32), max_zoom=15)
    folium.LayerControl(collapsed=True).add_to(result)
    return result


def create_network_map(network: Network, *, basemap=True) -> folium.Map:
    """Show all vertices, open roads and simulated closures."""
    return _map(network, basemap=basemap)


def create_route_map(network: Network, route: RouteResult, *, basemap=True, street_shapes=None) -> folium.Map:
    """Highlight the selected path, fitting bounds to that path."""
    return _map(network, path=route.path, basemap=basemap, street_shapes=street_shapes)


def create_comparison_map(network: Network, primary_route: RouteResult,
                          alternative_route: RouteResult | None, *, basemap=True, street_shapes=None) -> folium.Map:
    """Overlay the primary route and dashed alternative."""
    return _map(network, path=primary_route.path, alternative=alternative_route.path if alternative_route else (),
                basemap=basemap, street_shapes=street_shapes)


def create_delivery_map(network: Network, delivery_plan: DeliveryPlan, *, basemap=True, street_shapes=None) -> folium.Map:
    """Draw completed legs and number every scheduled destination."""
    return _map(network, path=delivery_plan.combined_path, scheduled=delivery_plan.ordered_stops,
                basemap=basemap, street_shapes=street_shapes)
