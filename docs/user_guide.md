# Operator guide

## Explore the sample

1. Open **Dashboard**. The six locations and eight roads total 45 km. Hover over a marker for its name, click for location details, or use the layer menu to toggle overlays.
2. In **Route Planner**, select Colombo Warehouse and Kadawatha. Set 40 km/h and calculate. The result includes road count, vertex sequence, measured algorithm time and estimated journey duration.
3. In **Route Comparison**, calculate the same pair. Read the distance and duration differences and use the map’s layer control to inspect shared segments.
4. Open **Road Closures**. Choose R3 under **Manually closed roads** and apply. The active route recalculates immediately. The before/current table compares against the preceding change. Selecting R7 and R8 cuts off Kadawatha. Use **Reopen manually closed roads** to clear the manual restrictions.
5. In **Priority Deliveries**, choose a starting point and select stops in your preferred tie-break order. Assign each a priority. Generate the plan to see numbered stops, completed legs and outstanding deliveries.
6. In **Algorithm Explorer**, inspect the adjacency list, enable the trace and run Dijkstra. Move the slider to see the exact comparisons, predecessor changes, tentative distances and pending heap entries. A blank predecessor or ∞ distance indicates a vertex that has yet to receive a path, except for the origin’s zero-distance entry.

## Read the two route distances

**Graph distance** is the sum of saved road weights used by Dijkstra to choose the stops. **Driving distance** is the length of the mapped car route through those same stops in the requested direction. It accounts for mapped streets and one-way restrictions. Different saved weights or a different required stop sequence can change which journey is shortest.

**Driving streets** uses blue for the selected route and dashed purple for the alternative. Closed network edges remain visible as red dashed graph connections. The app also sends weather-restricted locations to the street router as point exclusions. Manually closing a graph edge removes that connection from the planner; it does not designate a particular public street as closed. Routes longer than 20 locations have a section selector with a separate distance for each section. If a lookup fails, use **Retry street map** or switch to **Graph connections**.

## Check the weather at a stop

When you calculate a journey, the planners use the current model estimate. The destination and all possible intermediate locations are checked before Dijkstra runs. Click **Calculate route** again for a fresh assessment. In **Road Closures**, use **Refresh road weather**. Expand **Weather check** for the numeric code, location, model time and access decision.

Codes 0, 1, 2 and 3 permit travel. Under this app’s conservative policy, every listed fog, drizzle, rain, freezing precipitation, snow, shower and thunderstorm code restricts all incident roads. A restriction at the origin or destination blocks travel to a different location. Passing through an affected intermediate stop is excluded in either direction. A missing, unrecognised or out-of-date reading also puts that location on hold. A clear alternative can still be used.

Current conditions come from model estimates at network vertices. Road access in the real world may differ between these locations. For the original offline graph demonstration, turn off **Check live weather when planning** under **Settings and Data** and save preferences. Manual closures still apply.

Open **Weather Forecast** in the sidebar. Select a saved location and click **Show forecast**. The page displays a timestamped model estimate for current temperature, conditions and wind, followed by today's and the next two days' forecasts. Dates and times use the selected location's time zone. The precipitation column shows the highest hourly precipitation probability for each day.

Use **Refresh forecast** for an update. If the service is unavailable, the page identifies any previously loaded forecast for the same location. Loading weather sends the selected coordinates to Open-Meteo and requires internet access.

## Edit the network

**Manage Locations** adds and edits names, categories and coordinates. Use manual entry or enable the map picker and click a point. Saving assigns a stable ID. The delete form lists affected roads and requires confirmation.

In **Manage Roads**, choose **Add road**, then a starting location and an unconnected destination. Click **Fetch driving distance** to fill in the kilometres from OpenStreetMap-based car routing. Review or adjust the value and click **Save road**. **Edit road** offers the same lookup for an existing connection. Fetching creates a draft, so you can inspect the result before replacing a saved distance.

The provider measures its recommended driving route from start to end and snaps each point to a drivable road within 1 km. The app uses that single distance in both directions. One-way roads can make the actual return journey longer or shorter. If a location cannot be reached or the service is offline, enter the distance manually. Zero kilometres is valid.

Network edits refresh selections and invalidate derived results. Use **Calculate route**, **Compare routes** or **Generate delivery plan** after an edit. Closures automatically recalculate the selected route.

## Save, restore and reset

Open **Settings and Data** to change the default speed, disable geographical tiles or export JSON. An import replaces the current network only after validation. Load the sample or reset to an empty network through the confirmation prompt. Export first to retain your edits.

If a tile fails, the map shows a connectivity notice. The route tables, schedule and algorithm explorer remain available independently of the geographical background. The map component can require online display assets even with the basemap disabled.

For an invalid import, check the schema version, numeric field types, endpoint IDs and the 2 MiB limit against the sample JSON. Duplicate location names are compared after trimming and case folding. A disconnected destination requires an open sequence of roads linking it to the origin.
