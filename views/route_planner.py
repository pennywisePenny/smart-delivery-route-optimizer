"""Point-to-point routing."""
import streamlit as st
from views.common import page, route_inputs, summary, map_panel
from views.weather_routing import check_weather, planning_note, report, detour_note


def render(ws):
    """Calculate a route and show only results matching the current inputs."""
    page("Route planner", "Find the shortest open route. Duration uses your assumed travel speed.")
    request = route_inputs(ws, "route", active=True)
    if not request:
        return
    a, b = st.columns(2)
    planning_note(ws)
    if a.button("Calculate route", type="primary", icon=":material/route:"):
        check_weather(ws, request[0], [request[1]])
        ws.select_route(*request)
    if b.button("Clear route", disabled=ws.current_route is None):
        ws.clear_route()
    if ws.active_request == request and ws.current_route:
        report(ws, request[0], [request[1]])
        detour_note(ws, request, ws.current_route)
        if request[0] == request[1]:
            st.caption("The origin and destination coincide. This trip requires no road travel.")
        summary(ws.network, ws.current_route)
        map_panel(ws, "route", ws.current_route)
    else:
        map_panel(ws)
