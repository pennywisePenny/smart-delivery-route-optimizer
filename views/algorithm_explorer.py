"""Live inspection of graph structures and the actual Dijkstra execution."""
import streamlit as st
from services.route_service import calculate_route
from settings import MAX_TRACE_VERTICES
from views.common import page, metrics, table, route_inputs, summary
from views.weather_routing import check_weather, planning_note, report


def render(ws):
    """Inspect the graph and step through an optional recorded run."""
    page("Algorithm explorer", "Inspect the active adjacency list and step through Dijkstra’s algorithm.")
    request = route_inputs(ws, "explore")
    if not request:
        return
    can_trace = len(ws.network.locations) <= MAX_TRACE_VERTICES
    trace_on = st.checkbox("Record detailed trace", disabled=not can_trace,
                           help=f"Available for networks with up to {MAX_TRACE_VERTICES} vertices.")
    key = (ws.revision, request, trace_on)
    planning_note(ws)
    if st.button("Run Dijkstra", type="primary"):
        check_weather(ws, request[0], [request[1]])
        steps = [] if trace_on and can_trace else None
        route = calculate_route(ws.network, *request, graph=ws.graph, trace=steps)
        ws.results["explore"] = key, route, steps
    metrics([("Vertices (V)", len(ws.network.locations)), ("Open roads (E)", ws.graph.get_edge_count())])
    st.subheader("Adjacency list")
    st.code("\n".join(f"{v} → " + (", ".join(f"{w} ({d:g} km, {r})" for w, d, r in ws.graph.get_neighbors(v))
                                  or "∅") for v in ws.graph.get_vertices()), language=None)
    st.caption("Theoretical bounds · Adjacency storage O(V + E) · Dijkstra time O((V + E) log V)")
    saved = ws.results.get("explore")
    if not saved or saved[0] != key:
        return
    _, route, steps = saved
    report(ws, request[0], [request[1]])
    summary(ws.network, route)
    if steps:
        index = st.slider("Settled vertex step", 1, len(steps), 1) if len(steps) > 1 else 1
        step = steps[index - 1]
        st.subheader(f"Step {index} · {step['vertex']} at {step['distance']:g} km")
        if step["examined"]:
            table(step["examined"])
        else:
            st.caption("No outgoing edges examined at this step.")
        st.write("Tentative distances and predecessors")
        table([{"Vertex": v, "Distance (km)": "∞" if d is None else f"{d:g}",
                "Predecessor": " · ".join(step["predecessors"].get(v, ())) or "—"}
               for v, d in step["distances"].items()])
        st.write("Priority queue in removal order")
        st.code(str(step["queue"]), language=None)
