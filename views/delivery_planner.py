"""Priority-based multi-stop planner."""
import streamlit as st
from core.models import DeliveryStop
from services.route_service import calculate_delivery_plan
from views.common import page, table, sequence, metrics, map_panel
from settings import MAX_STOPS
from views.weather_routing import check_weather, planning_note, report

PRIORITIES = {1: "High", 2: "Medium", 3: "Low"}


def render(ws):
    """Plan deliveries in priority order, exposing completed and remaining stops."""
    page("Priority deliveries", "Visit urgent destinations first. Equal priorities follow your selection order.")
    n = ws.network
    if len(n.locations) < 2:
        st.info("Add at least two locations to schedule deliveries.")
        return
    label = lambda i: n.locations[i].name
    left, right = st.columns([3, 1])
    origin = left.selectbox("Starting location", list(n.locations), format_func=label)
    speed = right.number_input("Speed (km/h)", value=st.session_state.default_speed, step=1.0)
    ids = st.multiselect("Delivery destinations", [i for i in n.locations if i != origin],
                         format_func=label, max_selections=MAX_STOPS)
    stops = []
    for i, vertex in enumerate(ids):
        priority = st.selectbox(f"Priority for {label(vertex)}", list(PRIORITIES), 1,
                                format_func=PRIORITIES.get, key=f"priority_{vertex}")
        stops.append(DeliveryStop(vertex, priority, i))
    key = (ws.revision, origin, tuple(stops), speed)
    planning_note(ws)
    if st.button("Generate delivery plan", type="primary", disabled=not stops):
        check_weather(ws, origin, ids)
        ws.results["plan"] = (key, calculate_delivery_plan(ws.effective_network, origin, stops, speed, graph=ws.graph))
    saved = ws.results.get("plan")
    if not saved or saved[0] != key:
        return
    plan = saved[1]
    report(ws, origin, ids)
    if not plan.completed:
        st.warning(f"Partial plan. Could not reach {label(plan.failed_stop)}. Later stops remain uncompleted.")
    metrics([("Total distance", f"{plan.total_distance_km:g} km"),
             ("Estimated duration", f"{plan.total_time_minutes:g} min"),
             ("Completed stops", f"{len(plan.completed_stops)} / {len(stops)}")])
    st.subheader("Delivery schedule")
    priorities = {s.location_id: s.priority for s in stops}
    rows = []
    for i, vertex in enumerate(plan.ordered_stops):
        leg = plan.legs[i] if i < len(plan.legs) else None
        rows.append({"Stop": i + 1, "Location": label(vertex), "Priority":
                     {1: "🔴 High", 2: "🟠 Medium", 3: "🔵 Low"}[priorities[vertex]],
                     "Status": "Completed" if leg else "Uncompleted",
                     "Distance (km)": leg.total_distance_km if leg else None,
                     "Duration (min)": leg.estimated_time_minutes if leg else None,
                     "Leg": sequence(n, leg.path) if leg else "—"})
    table(rows)
    map_panel(ws, "delivery", plan)
