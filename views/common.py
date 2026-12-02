"""Shared navigation, route controls, tables and map panels."""
from copy import deepcopy
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium
from services import map_service as maps
from services.storage_service import load_sample_network
from views.street_map import street_paths


def navigate(page):
    """Navigate through the same sidebar state as the main menu."""
    st.session_state.navigation = page


def commit(ws, network, message, *, closures=False, reset_weather=False):
    """Commit, discard revision-scoped views and refresh all widget choices."""
    ws.replace(network, closures=closures, reset_weather=reset_weather)
    st.session_state.notice = message
    st.rerun()


def page(title, description):
    """Render the page heading and a short, actionable description."""
    st.title(title)
    st.caption(description)


def table(rows):
    """Display a responsive read-only data table without a synthetic index."""
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def road_rows(n, readings=None):
    """Summarize roads using location names and explicit closure labels."""
    return [{"Road": r.id, "From": n.locations[r.source_id].name,
             "To": n.locations[r.destination_id].name, "Distance (km)": r.distance_km,
             "Status": road_status(r, readings or {})} for r in n.roads.values()]


def road_status(road, readings):
    """Identify manual closures, adverse weather and missing weather separately."""
    reasons = ["Manual"] if road.is_closed else []
    endpoints = [readings[v] for v in (road.source_id, road.destination_id) if v in readings]
    if any(r.blocked and not r.issue for r in endpoints):
        reasons.append("Weather")
    if any(r.issue for r in endpoints):
        reasons.append("Unverified weather")
    return "Closed · " + " + ".join(reasons) if reasons else "Open"


def sequence(n, path):
    """Format a route in traversal order."""
    return " → ".join(n.locations[v].name for v in path) or "Unavailable"


def route_inputs(ws, key, active=False):
    """Render endpoint and speed controls bound to the current revision."""
    n = ws.network
    if not n.locations:
        st.info("Add a location or load the sample network to plan a route.")
        return None
    ids = list(n.locations)
    a, b, speed = ws.active_request if active and ws.active_request else (
        ids[0], ids[-1], st.session_state.default_speed)
    left, middle, right = st.columns([2, 2, 1])
    prefix = f"{key}_{ws.revision}"
    label = lambda v: n.locations[v].name
    origin = left.selectbox("Origin", ids, ids.index(a), format_func=label, key=prefix + "_a")
    dest = middle.selectbox("Destination", ids, ids.index(b), format_func=label, key=prefix + "_b")
    speed = right.number_input("Speed (km/h)", value=float(speed), step=1.0, key=prefix + "_speed")
    return origin, dest, speed


def metrics(items):
    """Render a responsive row of native metric cards."""
    for col, (label, value) in zip(st.columns(len(items)), items):
        col.metric(label, value, border=True)


def summary(n, route):
    """Render operational and algorithm metrics for a single route."""
    if not route.reachable:
        st.warning(route.message)
    else:
        st.success("Route available")
        metrics([("Graph distance", f"{route.total_distance_km:g} km"),
                 ("Estimated duration", f"{route.estimated_time_minutes:g} min"),
                 ("Road segments", len(route.road_ids))])
        st.text(sequence(n, route.path))
    st.caption(f"{len(route.visited_nodes)} vertices visited · Algorithm time {route.execution_time_ms:.3f} ms")


def map_panel(ws, kind="network", *args, picker=False):
    """Reuse a session-local map for unchanged inputs and return an optional click."""
    basemap = st.session_state.basemap
    shapes = street_paths(ws, kind, args) if kind != "network" else None
    key = (kind, basemap, picker, repr(args), shapes)
    # Keep just one map so repeated calculations do not accumulate old objects.
    cached = ws.results.get("map")
    if cached is None or cached[0] != key:
        factory = getattr(maps, f"create_{kind}_map")
        options = {"street_shapes": shapes} if kind != "network" else {}
        cached = (key, factory(ws.effective_network, *args, basemap=basemap, **options))
        ws.results["map"] = cached
    # The component rewrites Folium layer IDs in place while embedding the map.
    result = st_folium(deepcopy(cached[1]), height=400, use_container_width=True,
                       key=f"map_{ws.revision}_{kind}_{basemap}_{picker}",
                       returned_objects=["last_clicked"] if picker else [])
    st.caption("W Warehouse · C Customer · J Junction  |  Grey road · Red dashed closure"
               + ("  |  Blue selected route" if kind != "network" else "")
               + (" · Purple dashed alternative" if kind == "comparison" else ""))
    if shapes is None:
        st.caption("Straight lines show configured graph connections. Graph distances use the saved road weights.")
    else:
        st.caption("Dijkstra selects stops by graph distance. The driving line follows a distance-optimized car "
                   "route through those stops. Red dashes show manual and weather closures in the delivery graph. "
                   "Routing by Valhalla · [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) "
                   "· [Fix the map](https://www.openstreetmap.org/fixthemap)")
    if not basemap:
        st.caption("Geographical basemap is off.")
    else:
        st.caption("If tiles are unavailable, routes and tables remain available.")
    return result.get("last_clicked") if result else None


def confirm_replace(ws, sample):
    """Remember the requested operation across full reruns."""
    st.session_state.pending_replace = (st.session_state.navigation, ws.revision, sample)


def replacement_prompt(ws, selected):
    """Display a revision-bound confirmation, including after a widget rerun."""
    from core.models import Network
    pending = st.session_state.get("pending_replace")
    if not pending:
        return
    page_name, revision, sample = pending
    if page_name != selected or revision != ws.revision:
        del st.session_state.pending_replace
        return
    st.warning("Replace all locations, roads and closures in this session? "
               "Export the network first to keep a copy.")
    if st.button("Load sample network" if sample else "Reset to empty network", type="primary", key="confirm_replace"):
        commit(ws, load_sample_network() if sample else Network(),
               "Sample network loaded." if sample else "Network reset.", reset_weather=True)
    if st.button("Cancel", key="cancel_replace"):
        del st.session_state.pending_replace
        st.rerun()
