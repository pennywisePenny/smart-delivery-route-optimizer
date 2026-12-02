# Smart Delivery Route Optimizer

A local Streamlit application for the NIBM Programming Data Structures and Algorithms project. Build a weighted road network, find the shortest open route, compare an alternative, and schedule deliveries by priority. The Algorithm Explorer exposes the same Python heap and predecessor updates that produce the route shown on the map.

## Run on Windows

Open PowerShell in this folder with Python 3.12 on PATH. These commands use the virtual environment directly and work without activating it.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-tested.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open **http://127.0.0.1:8501**. The server binds to the loopback interface. Press Ctrl+C in the terminal to stop it. If the Python launcher manages your Python 3.12 installation, you can create the environment with `py -3.12 -m venv .venv`. On Linux or macOS use `python3.12 -m venv .venv` and substitute `.venv/bin/python` for the Windows executable.

The tested dependency snapshot includes the application and test tools. For a runtime-only installation, use `requirements.txt`. For development with compatible version ranges, use `requirements-dev.txt`.

## Try the assessment scenario

In **Route Planner**, click **Calculate route**. The **Driving streets** map traces a distance-optimized car route through the selected graph stops in order. It shows the mapped driving distance alongside the graph result. Switch to **Graph connections** to inspect the original schematic. Street maps are also available for route comparisons, closure simulations and completed delivery legs.

**Route Planner checks weather by default.** Choose an origin and destination, then click **Calculate route**. The app checks Open-Meteo’s current numeric weather code at the endpoints and along potential detours. For this project's conservative dispatch policy, codes **0–3** allow travel. Every other listed code closes all roads touching that location in both directions. An unknown, missing or stale reading puts those roads on hold. These are planning restrictions, not official road-closure reports.

The route result shows each location’s code, the reason for a restriction and the distance added by a detour. If the destination is affected or all approaches are blocked, the planner reports it as unreachable. Recalculate to check for improvements. Manual closures remain in effect until the operator reopens them. Comparison and priority deliveries use the same restrictions.

Open **Weather Forecast**, select a saved location and click **Show forecast** to see current conditions and a three-day outlook in the location’s time zone. **Refresh forecast** requests an update. Live weather uses Open-Meteo’s keyless, non-commercial API for this academic project. [Weather API](https://open-meteo.com/en/docs) · [Provider terms](https://open-meteo.com/en/terms)

To add a measured road, open **Manage Roads**, choose the two locations, click **Fetch driving distance**, then **Save road**. Existing roads support the same lookup under **Edit road**. Fetching requires internet access and sends the two coordinates to the FOSSGIS car-routing service. Manual entry is available offline. Saved distances are included in network JSON exports.

The first session opens with six Colombo-area locations and eight bidirectional roads. Choose Colombo Warehouse as the origin, Kadawatha as the destination and 40 km/h as the speed. The examples below assume favourable weather. For a repeatable offline demonstration, turn off **Check live weather when planning** in **Settings and Data**.

| Action | Expected result |
| --- | --- |
| Calculate the primary route | A → B → C → D → F, 16 km, 24 min |
| Compare routes | A → C → D → F, 17 km, 25.5 min |
| Close R3 in Road Closures | 1 additional kilometre and 1.5 additional minutes |
| Close R7 and R8 | Kadawatha is unreachable |
| Reopen manually closed roads | The 16 km route returns in favourable weather |

In Algorithm Explorer, enable **Record detailed trace** and move through the settled vertices. In Priority Deliveries, select destinations in tie-break order and assign their priorities. Settings and Data exports the saved network, including manual closures, as `delivery_network.json`. Weather restrictions are temporary session data.

## Test

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest --cov=core --cov=services --cov-report=term-missing
```

The suite covers the specification’s T01–T35 scenarios, queues with stale entries, zero-weight cycles, strict JSON validation, geographic overlays, and end-to-end Streamlit widget workflows. The tests run without external map services.

### Verified on Windows

- Python 3.12.4 with Streamlit 1.67.0, Folium 0.20.0, streamlit-folium 0.28.0 and Pandas 2.3.3. The dependency check passed.
- All 160 pytest cases passed with 100% statement coverage across `core/` and `services/`. The suite exercises street geometry, weather detours, blocked destinations, network editing, delivery plans and JSON exchange. A live Chrome check drew the sample Colombo Warehouse–Kadawatha route through its chosen stops and verified the schematic toggle. The mapped distance was 19.19 km for the 16 km sample graph route.
- A live Chrome check fetched 11.456 km from Colombo Warehouse to Kiribathgoda and saved the new road. Provider data can change.
- Chrome displayed the six sample markers, a live OpenStreetMap tile and contributor attribution. Browser checks exercised route calculation, JSON download, invalid and valid upload, coordinate selection, a simulated tile outage and basemap-disabled rendering. At a 390-pixel mobile viewport, the dashboard fit the viewport width.
- Across 1,000 A-to-F searches on a prebuilt sample graph, median algorithm time was 0.0067 ms and the maximum was 0.0833 ms on the test machine. These measurements exclude map and UI rendering.

The installation and browser checks used Windows. Linux and macOS have setup instructions and have not been independently tested.

## Project guide

| Directory | Responsibility |
| --- | --- |
| `core/` | Domain records, adjacency lists, heap-based Dijkstra, edge exclusions and priority scheduling |
| `services/` | Validated edits, route orchestration, session revisions, maps and JSON exchange |
| `views/` | Ten operator pages and shared presentation components |
| `data/` | Versioned Colombo demonstration network |
| `tests/` | Offline unit, integration, map and Streamlit acceptance tests |
| `assets/` | Application icon |
| `docs/` | Design, algorithm walkthrough and operating guide |

Read the [user guide](docs/user_guide.md), [algorithm walkthrough](docs/algorithm_explanation.md) and [architecture and service reference](docs/architecture.md).

## Coursework evidence

| Learning outcome or proposed feature | Where to inspect it | How to demonstrate it |
| --- | --- | --- |
| Implement a permitted data structure | `core/graph.py` builds a weighted graph from neighbor dictionaries. Each open road appears at both endpoints. | In Algorithm Explorer, find R3 under B and C. Close it in Road Closures and inspect the adjacency list again. |
| Identify the shortest path and explain complexity | `core/dijkstra.py` records improvements to distances and predecessors. The algorithm guide derives the graph storage and search bounds. | Run the detailed trace from A to F. At B, the distance to C improves from 8 km to 7 km. |
| Use sorting in an application | `core/priority_planner.py` sorts stops by numeric priority and input order before routing each leg. | Give two stops equal urgency and a third higher urgency. Check the first destination and the order of the tied stops. |
| Simulate closures and compare routes | `core/alternatives.py`, `services/weather_routing.py` and `tests/test_weather_routing.py` | Compare the 16 km and 17 km routes on the sample. The repeatable weather test places code 95 at Peliyagoda and code 99 at Kadawatha to exercise a detour and a blocked destination. |

For an offline reproduction of the weather scenario, run `python -m pytest tests/test_weather_routing.py -k detours_destination_and_manual_closures -v` using the project environment. The test supplies controlled weather readings, so its result is independent of the day's forecast. The full test commands and setup appear above.

## Operating assumptions

The sample coordinates and road weights are illustrative. Journey duration uses the configured graph distance and assumed speed. A session owns its network in memory, so export changes before ending the session. Dijkstra, tabular results and the algorithm trace run locally. Basemap tiles, street tracing and some display assets require a network connection.

Street geometry uses the FOSSGIS Valhalla demo server with distance-based car costing. It receives the ordered coordinates and weather-restricted locations from the current assessment. Set `DELIVERY_VALHALLA_URL` to your own Valhalla route endpoint to change providers. The independent OSRM road-weight lookup remains available in Manage Roads. [Valhalla routing API](https://valhalla.github.io/valhalla/api/route/api-reference/)

The application uses free OpenStreetMap tiles for lightweight demonstration. Customer names stay in the application and its map overlay. The browser requests visible tiles by zoom and tile coordinates. Configure a different provider using `DELIVERY_TILE_URL` and `DELIVERY_TILE_ATTRIBUTION` before startup. Use the provider’s HTTPS tile template and required attribution. [OpenStreetMap tile policy](https://operations.osmfoundation.org/policies/tiles/)

Road-distance lookup defaults to the public FOSSGIS OSRM car service. To use your own OSRM car server, set `DELIVERY_OSRM_URL` to its base URL before startup. The client appends `/route/v1/driving/…`. The service receives the coordinates on each lookup and may log them. Its driving distance becomes a single bidirectional edge after saving. [Provider and usage policy](https://routing.openstreetmap.de/about.html) · [OSRM Route API](https://project-osrm.org/docs/v5.24.0/api/#route-service)
