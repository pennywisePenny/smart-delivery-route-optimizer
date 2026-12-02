"""Explain weather decisions alongside route results."""
from datetime import datetime, timezone
import streamlit as st
from services.weather_service import CONDITIONS
from services.route_service import calculate_route
from views.common import sequence, table


def check_weather(ws, origin, destinations, *, refresh=True):
    """Refresh the session's effective road network for the selected journey."""
    if ws.weather_enabled:
        with st.spinner("Checking weather at endpoints and possible detours…"):
            ws.assess_weather(origin, destinations, refresh=refresh)


def planning_note(ws):
    """Make the planning mode visible before a calculation."""
    if ws.weather_enabled:
        st.caption("Weather checks are on. Planning sends coordinates along possible routes to Open-Meteo.")
    else:
        st.info("Manual-closures-only mode. Enable weather checks in Settings and Data.")


def report(ws, origin, destinations):
    """Show the affected endpoints and the numerical codes that changed road access."""
    if not ws.checked_ids:
        return
    rows = []
    for vertex, reading in ws.readings.items():
        if vertex not in ws.checked_ids:
            continue
        role = "Origin" if vertex == origin else "Destination" if vertex in destinations else "Connected location"
        decision = "On hold" if reading.issue else "Weather closure" if reading.blocked else "Open"
        reason = reading.issue or CONDITIONS[reading.code]
        if reading.blocked and (vertex == origin or vertex in destinations):
            st.warning(f"{role} · {ws.network.locations[vertex].name} · {decision}. {reason}.")
        rows.append({"Location": ws.network.locations[vertex].name, "Role": role, "WMO code": reading.code,
                     "Conditions / issue": reason, "Road access": decision,
                     "Model time (UTC)": datetime.fromtimestamp(reading.valid_at, timezone.utc).strftime("%H:%M")
                     if reading.valid_at is not None else "—"})
    checked = datetime.fromtimestamp(ws.checked_at, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    restricted = sum(ws.readings[v].blocked for v in ws.checked_ids)
    with st.expander(f"Weather check · {len(rows)} locations · {restricted} restricted", expanded=bool(restricted)):
        st.caption(f"Checked {checked}. Codes 0–3 allow travel. All other listed codes close incident roads. "
                   "Unverified locations are on hold. [Weather data by Open-Meteo](https://open-meteo.com/)")
        table(rows)


def detour_note(ws, request, current):
    """Explain the change against the same journey with manual closures alone."""
    if not any(r.blocked for r in ws.readings.values()):
        return
    previous = calculate_route(ws.network, *request)
    if previous.reachable and previous.path != current.path:
        st.caption(f"Before weather restrictions · {previous.total_distance_km:g} km")
        st.text(sequence(ws.network, previous.path))
        if current.reachable:
            extra = current.total_distance_km - previous.total_distance_km
            st.info(f"Weather detour · {current.total_distance_km:g} km ({extra:+g} km).")
        else:
            st.warning("Weather restrictions leave no open route for this journey.")
