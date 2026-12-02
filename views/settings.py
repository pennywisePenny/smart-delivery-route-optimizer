"""Preferences, import, export and explicit replacement of session data."""
import streamlit as st
from services.storage_service import export_network, import_network
from services.validation_service import validate_speed
from views.common import page, commit, confirm_replace


def render(ws):
    """Manage per-session defaults and schema-versioned network files."""
    page("Settings and data", "Manage planning defaults and keep a copy of your network.")
    st.subheader("Planning defaults")
    with st.form("preferences"):
        speed = st.number_input("Default assumed speed (km/h)", value=st.session_state.default_speed)
        tiles = st.checkbox("Show geographical basemap", value=st.session_state.basemap)
        weather = st.checkbox("Check live weather when planning", value=ws.weather_enabled,
                              help="Disable for offline planning using manual closures only.")
        if st.form_submit_button("Save preferences"):
            validate_speed(speed)
            st.session_state.default_speed = float(speed)
            st.session_state.basemap = tiles
            ws.set_weather_enabled(weather)
            st.success("Preferences saved for this session.")
    st.divider()
    st.subheader("Network files")
    st.write("Export your network before closing the browser. A session or server restart may clear your data.")
    st.download_button("Export network JSON", export_network(ws.network), file_name="delivery_network.json",
                       mime="application/json", icon=":material/download:")
    upload = st.file_uploader("Import a network (schema v1, up to 2 MB)", type=["json"],
                              key=f"upload_{ws.revision}")
    if upload:
        st.caption("Importing replaces the current network after the entire file passes validation.")
        if st.button("Import and replace network", type="primary", key=f"import_{upload.file_id}"):
            commit(ws, import_network(upload.getvalue()), "Network imported.", reset_weather=True)
    st.divider()
    st.subheader("Replace network")
    a, b = st.columns(2)
    if a.button("Load sample network"):
        confirm_replace(ws, True)
    if b.button("Reset network"):
        confirm_replace(ws, False)
