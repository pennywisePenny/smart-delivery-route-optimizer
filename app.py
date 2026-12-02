"""Smart Delivery Route Optimizer — local Streamlit entry point."""
import logging
from pathlib import Path
import streamlit as st
from core.checks import ValidationError
from services.storage_service import load_sample_network
from services.workspace import Workspace
from settings import DEFAULT_SPEED
from views.common import replacement_prompt
from views import (algorithm_explorer, dashboard, delivery_planner, locations, road_closures,
                   roads, route_comparison, route_planner, settings, weather)

st.set_page_config(page_title="Smart Delivery Route Optimizer",
                   page_icon=str(Path(__file__).parent / "assets" / "route-icon.png"),
                   layout="wide", initial_sidebar_state="expanded")

PAGES = {"Dashboard": dashboard, "Manage Locations": locations, "Manage Roads": roads,
         "Route Planner": route_planner, "Road Closures": road_closures, "Route Comparison": route_comparison,
         "Priority Deliveries": delivery_planner, "Algorithm Explorer": algorithm_explorer,
         "Weather Forecast": weather, "Settings and Data": settings}


def main():
    """Initialize one private workspace per browser session and display the selected page."""
    if "workspace" not in st.session_state:
        st.session_state.workspace = Workspace(load_sample_network())
    st.session_state.setdefault("default_speed", DEFAULT_SPEED)
    st.session_state.setdefault("basemap", True)
    ws = st.session_state.workspace
    with st.sidebar:
        st.header(":material/route: Smart Delivery")
        st.caption("ROUTE OPTIMIZER")
        st.divider()
        selected = st.radio("Workspace", list(PAGES), key="navigation")
        st.divider()
        network_status = st.empty()
    if notice := st.session_state.pop("notice", None):
        st.success(notice)
    try:
        PAGES[selected].render(ws)
        replacement_prompt(ws, selected)
    except ValidationError as exc:
        st.error(str(exc))
    except Exception:
        logging.exception("Could not render the selected view")
        st.error("This page could not finish the operation. Check the server log for details.")
    network_status.caption(f"{len(ws.network.locations)} locations · {ws.graph.get_edge_count()} open roads")


if __name__ == "__main__":
    main()
