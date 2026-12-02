"""Create, edit and delete delivery locations."""
from uuid import uuid4
import streamlit as st
from core.models import Location
from services import network_service as service
from services.validation_service import LOCATION_TYPES
from views.common import page, commit, map_panel, table


def render(ws):
    """Manage locations and inspect cascading road deletions before committing."""
    page("Manage locations", "Maintain warehouses, customers and junctions in your network.")
    n = ws.network
    if n.locations:
        table([{"ID": v.id, "Name": v.name, "Type": v.location_type, "Latitude": v.latitude,
                "Longitude": v.longitude} for v in n.locations.values()])
    mode = st.radio("Action", ["Add location", "Edit location", "Delete location"] if n.locations else
                    ["Add location"], horizontal=True, key="location_mode")
    v = None
    if mode != "Add location":
        selected = st.selectbox("Location", list(n.locations), format_func=lambda i: n.locations[i].name)
        v = n.locations[selected]
    if mode == "Delete location":
        roads = [r.id for r in n.roads.values() if v.id in (r.source_id, r.destination_id)]
        st.warning(f"Deleting this location also removes {len(roads)} connected roads.")
        if roads:
            st.text(", ".join(roads))
        confirmed = st.checkbox("Confirm location and connected road deletion", key=f"del_loc_{v.id}_{ws.revision}")
        if st.button("Delete location", disabled=not confirmed, type="primary"):
            commit(ws, service.delete_location(n, v.id), "Location and connected roads deleted.")
        return
    prefix = f"loc_{ws.revision}_{v.id if v else 'new'}"
    lat, lon = (v.latitude, v.longitude) if v else (6.96, 79.91)
    if st.toggle("Pick coordinates on the map", key=prefix + "_pick"):
        click = map_panel(ws, picker=True)
        if click and st.session_state.get(prefix + "_last") != click:
            st.session_state[prefix + "_last"] = click
            st.session_state[prefix + "_lat"] = float(click["lat"])
            st.session_state[prefix + "_lon"] = (float(click["lng"]) + 180) % 360 - 180
    with st.form(prefix):
        name = st.text_input("Location name", value=v.name if v else "")
        kind = st.selectbox("Location type", LOCATION_TYPES,
                            LOCATION_TYPES.index(v.location_type) if v else 1)
        left, right = st.columns(2)
        lat = left.number_input("Latitude", value=float(lat), format="%.6f", key=prefix + "_lat")
        lon = right.number_input("Longitude", value=float(lon), format="%.6f", key=prefix + "_lon")
        if st.form_submit_button("Save location", type="primary"):
            changes = dict(name=name.strip(), latitude=lat, longitude=lon, location_type=kind)
            candidate = (service.update_location(n, v.id, changes) if v else
                         service.add_location(n, Location(id=uuid4().hex, **changes)))
            commit(ws, candidate, "Location saved.")
