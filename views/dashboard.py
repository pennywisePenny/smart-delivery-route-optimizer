"""Network overview and shortcuts."""
import streamlit as st
from views.common import page, metrics, map_panel, navigate, confirm_replace


def render(ws):
    """Show the active network, its size and shortcuts to common actions."""
    page("Network dashboard", "Monitor your delivery network and plan a journey.")
    n = ws.network
    active = ws.graph.get_edge_count()
    metrics([("Locations", len(n.locations)), ("Roads", len(n.roads)), ("Active roads", active),
             ("Closed roads", len(n.roads) - active),
             ("Network distance", f"{sum(r.distance_km for r in n.roads.values()):g} km")])
    map_col, actions = st.columns([3, 1], gap="large")
    with map_col:
        st.subheader("Delivery network")
        map_panel(ws)
    with actions:
        st.subheader("Quick actions")
        for title, target, icon in [("Calculate route", "Route Planner", "route"),
                                    ("Plan deliveries", "Priority Deliveries", "local_shipping"),
                                    ("Add location", "Manage Locations", "add_location_alt"),
                                    ("Add road", "Manage Roads", "add_road")]:
            st.button(title, icon=f":material/{icon}:", width="stretch",
                      type="primary" if target == "Route Planner" else "secondary",
                      on_click=navigate, args=(target,))
        st.divider()
        if st.button("Load sample network", width="stretch"):
            confirm_replace(ws, True)
        st.caption("The Colombo sample uses illustrative coordinates and road distances.")
