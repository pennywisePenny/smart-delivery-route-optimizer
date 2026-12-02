"""Road inventory and distance editing."""
from uuid import uuid4
import streamlit as st
from core.models import Road
from core.checks import ValidationError
from services import network_service as service
from services.distance_service import fetch_driving_distance
from views.common import page, commit, road_rows, table


def render(ws):
    """Edit distances and confirm deletions for bidirectional roads."""
    page("Manage roads", "Connect pairs of locations with a configured distance in kilometres.")
    n = ws.network
    if len(n.locations) < 2:
        st.info("Add at least two locations to create a road.")
        return
    if n.roads:
        table(road_rows(n, ws.readings))
    mode = st.radio("Action", ["Add road", "Edit road", "Delete road"] if n.roads else ["Add road"],
                    horizontal=True, key="road_mode")
    r = None
    if mode != "Add road":
        rid = st.selectbox("Road", list(n.roads),
                           format_func=lambda i: f"{i} · {n.locations[n.roads[i].source_id].name} ↔ "
                                                 f"{n.locations[n.roads[i].destination_id].name}")
        r = n.roads[rid]
    if mode == "Delete road":
        confirmed = st.checkbox("Confirm road deletion", key=f"del_road_{rid}_{ws.revision}")
        if st.button("Delete road", disabled=not confirmed, type="primary"):
            commit(ws, service.delete_road(n, rid), "Road deleted.")
        return
    if r:
        src, dst = r.source_id, r.destination_id
    else:
        label = lambda i: n.locations[i].name
        a, b = st.columns(2)
        src = a.selectbox("Starting location", list(n.locations), format_func=label)
        connected = {road.destination_id if road.source_id == src else road.source_id
                     for road in n.roads.values() if src in (road.source_id, road.destination_id)}
        available = [i for i in n.locations if i != src and i not in connected]
        if not available:
            st.info("This location already has a road to every other location. Choose another start or edit a road.")
            return
        dst = b.selectbox("Ending location", available, format_func=label)

    st.caption("Fetch sends the two coordinates to the driving-distance service. "
               "The saved distance applies in both directions. "
               "Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · "
               "[Fix the map](https://www.openstreetmap.org/fixthemap)")
    field = f"distance_{(ws.revision, src, dst, mode)}"
    if st.button("Fetch driving distance", icon=":material/route:"):
        try:
            with st.spinner("Looking up the driving distance…"):
                km = fetch_driving_distance(n.locations[src], n.locations[dst])
            st.session_state[field] = km
            st.success(f"Driving distance fetched: {km:,.4f} km. Review it and save the road.")
        except ValidationError as exc:
            st.warning(str(exc))
    if field not in st.session_state and r:
        st.session_state[field] = float(r.distance_km)
    distance = st.number_input("Distance (km)", value=None, format="%.4f", step=0.1,
                               placeholder="Fetch or enter a distance", key=field)
    if st.button("Save road", type="primary", disabled=distance is None):
        candidate = (service.update_road(n, r.id, {"distance_km": distance}) if r else
                     service.add_road(n, Road(uuid4().hex, src, dst, distance)))
        commit(ws, candidate, "Road saved.")
