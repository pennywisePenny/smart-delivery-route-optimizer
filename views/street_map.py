"""Resolve and cache only the street paths currently displayed in the session."""
import streamlit as st

from core.checks import ValidationError
from services.street_service import MAX_POINTS, fetch_street_shape


def street_paths(ws, kind, results):
    """Return ordered street overlays; an empty overlay leaves the affected path undrawn."""
    paths = [result.combined_path if kind == "delivery" else result.path for result in results if result]
    if not any(len(path) > 1 for path in paths):
        return None
    mode = st.radio("Route map", ["Driving streets", "Graph connections"], horizontal=True,
                    key=f"map_mode_{kind}")
    if mode == "Graph connections":
        return None
    network = ws.network

    def point(vertex):
        place = network.locations[vertex]
        return (place.latitude, place.longitude)

    avoid = tuple(sorted({point(v) for v in ws.checked_ids if ws.readings[v].blocked}))
    cache = ws.results.setdefault("street_shapes", {})
    shapes = []
    for index, path in enumerate(paths):
        if len(path) < 2:
            shapes.append(None)
            continue
        label = "Alternative" if index else "Selected route"
        section = path
        if len(path) > MAX_POINTS:
            starts = list(range(0, len(path) - 1, MAX_POINTS - 1))
            start = st.selectbox(f"{label} map section", starts,
                                 format_func=lambda i: f"{network.locations[path[i]].name} → "
                                 f"{network.locations[path[min(i + MAX_POINTS - 1, len(path) - 1)]].name}",
                                 key=f"street_section_{kind}_{index}_{ws.revision}")
            section = path[start:start + MAX_POINTS]
        stops = tuple(point(v) for v in section)
        key = (stops, avoid)
        if key not in cache:
            # Bound map memory even in a session that explores many delivery plans.
            if len(cache) >= 16:
                del cache[next(iter(cache))]
            try:
                with st.spinner("Tracing the driving route on OpenStreetMap…"):
                    cache[key] = fetch_street_shape(stops, avoid)
            except ValidationError as exc:
                cache[key] = str(exc)
        entry = cache[key]
        if isinstance(entry, str):
            st.warning(f"{label} · {entry}")
            if st.button(f"Retry street map · {label}", key=f"retry_street_{kind}_{index}"):
                del cache[key]
                st.rerun()
            shapes.append(None)
        else:
            scope = "shown section" if len(section) < len(path) else label
            st.caption(f"Driving distance · {scope} · {entry.distance_km:,.2f} km")
            shapes.append(entry)
    return tuple(shapes)
