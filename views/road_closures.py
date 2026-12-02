"""Simulated closures and route impact measurements."""
import streamlit as st
from services.network_service import set_closures, reopen_all_roads
from views.common import page, route_inputs, commit, road_rows, table, sequence, map_panel
from views.weather_routing import check_weather, planning_note, report


def render(ws):
    """Recalculate active routes after any closure change, retaining a one-change baseline."""
    page("Road closures", "Inspect weather restrictions, manage manual closures and measure the route impact.")
    n = ws.network
    request = route_inputs(ws, "closure", active=True)
    if not request:
        return
    planning_note(ws)
    refresh = ws.weather_enabled and st.button("Refresh road weather")
    check_weather(ws, request[0], [request[1]], refresh=refresh)
    current = ws.select_route(*request)
    report(ws, request[0], [request[1]])
    closed = {i for i, r in n.roads.items() if r.is_closed}
    if n.roads:
        table(road_rows(n, ws.readings))
        desired = st.multiselect("Manually closed roads", list(n.roads), default=[i for i in n.roads if i in closed],
                                 format_func=lambda i: f"{i} · {n.locations[n.roads[i].source_id].name} ↔ "
                                                       f"{n.locations[n.roads[i].destination_id].name}",
                                 key=f"closures_{ws.revision}")
        a, b = st.columns(2)
        if a.button("Apply closures", disabled=set(desired) == closed, type="primary"):
            commit(ws, set_closures(n, set(desired)), "Road conditions updated.", closures=True)
        if b.button("Reopen manually closed roads", disabled=not closed):
            commit(ws, reopen_all_roads(n), "Manual closures cleared.", closures=True)
    st.subheader("Route impact")
    baseline = ws.closure_baseline
    if baseline:
        st.caption("Before the most recent road change")
        st.text(sequence(n, baseline.path))
    st.caption("Current route")
    st.text(sequence(n, current.path))
    if not current.reachable:
        st.warning(current.message)
    rows = []
    for label, field in [("Distance (km)", "total_distance_km"), ("Estimated duration (min)", "estimated_time_minutes")]:
        old, new = getattr(baseline, field, None), getattr(current, field)
        delta = new - old if new is not None and old is not None else None
        rows.append({"Metric": label, "Before": "—" if old is None else f"{old:g}",
                     "Current": "—" if new is None else f"{new:g}", "Change": "—" if delta is None else f"{delta:+g}"})
    table(rows)
    map_panel(ws, "route", current)
