# Architecture and service reference

## From edit to route

```text
Browser → Streamlit page → validated network edit → session Workspace
                                                      ↓
                                             revision + active graph
                                                      ↓
                                  route service → Dijkstra → RouteResult
                                                      ↓
                                           table and Folium overlay

Browser → visible geographical tiles
Manage Roads → OSRM car service → proposed distance in km → operator saves road
Weather Forecast → Open-Meteo Forecast API → location-specific model estimate and daily outlook
Route calculation → batch current weather codes → apply incident-road restrictions → Dijkstra
JSON upload → parse → validate all records → replace the session network
```

`app.py` creates one Workspace per Streamlit session and dispatches sidebar navigation. The core package can run independently of Streamlit, Pandas and Folium. No shared mutable cache contains user networks.

## Internal Python interfaces

| Module | Calls and return values |
| --- | --- |
| `services.network_service` | `add_location`, `update_location`, `delete_location`, `add_road`, `update_road`, `delete_road`, `set_road_closed`, `set_closures` and `reopen_all_roads` return a new Network. The caller commits that value. |
| `services.validation_service` | `validate_location`, `validate_road`, `validate_network`, `validate_speed` and `validate_route_request` raise a controlled ValidationError for invalid data. |
| `services.route_service` | `calculate_route(network, origin_id, destination_id, speed_kmh)` returns a RouteResult. `compare_routes` accepts the same inputs and returns the primary route plus an optional alternative. `calculate_delivery_plan(network, origin_id, stops, speed_kmh)` returns a DeliveryPlan. |
| `services.distance_service` | `fetch_driving_distance(source, destination)` sends two coordinate pairs to an OSRM car endpoint and converts its first recommended route's distance from metres to kilometres. Errors are reported as validation messages. |
| `services.weather_service` | `fetch_forecast(location)` sends the selected coordinates to Open-Meteo, requests local time, and parses current conditions and three daily forecasts. The weather page retains successful results per location and coordinates within the current network revision. |
| `services.weather_routing` | Collect the origin's connected component plus selected destinations, request current WMO codes in batches of up to 50 coordinates, and build an effective network combining manual closures and weather restrictions. The full component includes roads that could become available after a manual reopening. |
| `services.storage_service` | `load_sample_network()` and `import_network(json_bytes)` return validated networks. `export_network(network)` returns UTF-8 bytes. |
| `services.map_service` | `create_network_map`, `create_route_map`, `create_comparison_map` and `create_delivery_map` return Folium maps. Each accepts the keyword `basemap=False`. |

The route service accepts a graph for the same network revision to reuse work. With ordinary service calls, it builds the graph itself. An unreachable RouteResult contains empty path and road lists and null distance and duration. The visited order remains available for explanation.

## Persistence and validation

Schema version 1 has three top-level fields, `schema_version`, `locations` and `roads`. The full [sample network](../data/sample_network.json) is a valid import template. Records use the dataclass field names and require JSON numbers for coordinates and distances, and true JSON booleans for closures. The importer rejects unknown fields and duplicate keys, IDs, normalized names and undirected endpoint pairs. The two record types have independent ID namespaces.

The service validates a complete candidate before returning it. Immutable Location and Road records permit copy-on-write edits. Deleting a location removes its incident roads. A successful edit advances the revision, rebuilds the graph and clears derived state. Closure commits preserve the preceding active route as a comparison baseline and recalculate that request against the new graph. Planner and explorer views also check the current selection and speed before displaying saved results.

Map objects are cached in the session for matching display inputs. The embedder receives a copy because it rewrites Folium layer identifiers. Operator-entered names are escaped for HTML and JavaScript template literals. Imported JSON is parsed as data. The application keeps Streamlit's default security protections.

Result maps send each chosen path section to Valhalla with a break waypoint at every graph vertex, shortest-distance car costing and hierarchy pruning disabled. GeoJSON longitude/latitude pairs are converted to Leaflet latitude/longitude. The service validates the leg count and geometry before drawing a street layer. The cache keys include ordered coordinates and weather exclusions, so changes in direction, coordinates, detours or exclusions cannot reuse an incompatible shape. Network overview maps continue to show configured connections.

## Implementation choices

- Each vertex has an ordered neighbor dictionary. Iterating its entries yields the requested neighbor, weight and road ID triples. This representation allows constant-time duplicate checks and edge deletion while retaining adjacency-list storage.
- Services return replacement networks so failed edits and imports cannot partially change the session.
- IDs allow 1–100 ASCII letters, digits, hyphens and underscores. New records receive UUID-derived identifiers. Road labels in forms also show their endpoints.
- Resource limits are centralized in `settings.py`. Initial limits are 500 locations, 2,000 roads, 50 stops, 100 name characters, 100 trace vertices and 2 MiB per import. Keep Streamlit's upload ceiling aligned when changing the import limit.
- The minimum Streamlit version is 1.50 for the layout APIs used here. Exact Windows package versions are in `requirements-tested.txt`.
- Settings persist for the browser session. Network exports contain domain data and road status. UI preferences and calculated results are session-local.
- Deployment targets a single local computer. Road-distance lookup uses OSRM, with a process-wide limit of one request per second. Dijkstra runs locally. Live weather-aware planning requires internet access. Manual-only planning works offline.
- Routing uses UTC Unix timestamps and current model codes. A reading over one hour old or over five minutes in the future is held. Each planner calculation refreshes its component. The closure editor reuses a recent assessment for up to five minutes between UI interactions. A failed batch places that batch and remaining unchecked locations on hold. Earlier verified locations can still form a detour. Markers and road maps use the effective network, while edits and schema-v1 JSON use the saved network. Sample replacement and import clear weather assessments.
