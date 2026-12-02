"""Compare the two calculated routes."""
import streamlit as st
from services.route_service import compare_routes
from views.common import page, route_inputs, table, map_panel, sequence
from views.weather_routing import check_weather, planning_note, report


def render(ws):
    """Show distance, duration, path and overlap for both route choices."""
    page("Route comparison", "Compare the shortest path with a distinct route through the open network.")
    request = route_inputs(ws, "comparison")
    if not request:
        return
    key = (ws.revision, request)
    planning_note(ws)
    if st.button("Compare routes", type="primary"):
        check_weather(ws, request[0], [request[1]])
        with st.spinner("Checking each road on the primary path…"):
            ws.results["comparison"] = (key, compare_routes(ws.effective_network, *request, graph=ws.graph))
    saved = ws.results.get("comparison")
    if not saved or saved[0] != key:
        return
    primary, other = saved[1]
    report(ws, request[0], [request[1]])
    if not primary.reachable:
        st.warning(primary.message)
    if not other:
        st.info("No alternative route is available.")
    rows = []
    for label, route in (("Primary", primary), ("Alternative", other)):
        if route and route.reachable:
            rows.append({"Route": label, "Distance (km)": route.total_distance_km,
                         "Duration (min)": route.estimated_time_minutes, "Segments": len(route.road_ids),
                         "Extra km": route.total_distance_km - primary.total_distance_km,
                         "Extra min": route.estimated_time_minutes - primary.estimated_time_minutes,
                         "Sequence": sequence(ws.network, route.path)})
    if rows:
        table(rows)
    map_panel(ws, "comparison", primary, other)
