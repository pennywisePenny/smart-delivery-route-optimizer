# Algorithm walkthrough

## Read the graph

A location is a vertex. A road is an undirected edge whose weight is its configured distance in kilometres. R1 adds the neighbors B to A and A to B, each with weight 4. Closing R1 omits both entries when building the next graph. A stays in the graph even if all its roads close.

The graph stores one neighbor dictionary per vertex and one pair of endpoints per road. The two directional entries per road give O(V + E) total space. Building the graph takes O(V + E) expected time. Inspect the active adjacency list on the Algorithm Explorer page.

## Follow the sample search

Start at A with distance zero. Other vertices start at infinity. The priority queue is a binary min-heap of distance and vertex ID. A pop selects the smallest tentative distance. A tie uses the stable vertex ID.

| Settled vertex | Distance from A | Newly improved tentative distances |
| --- | ---: | --- |
| A | 0 | B = 4, C = 8 |
| B | 4 | C = 7 through R3, E = 9 |
| C | 7 | D = 11 through R5 |
| E | 9 | F = 19 through R8 |
| D | 11 | F = 16 through R7 |
| F | 16 | Destination settled |

Each improvement replaces a predecessor and pushes a new heap entry. The old C entry with distance 8 remains queued. Its eventual pop exceeds the recorded distance of 7, so the algorithm skips it. Strict improvement prevents a zero-weight cycle from creating a predecessor loop. Stopping when the destination is settled is valid because every remaining road has non-negative weight.

Follow predecessors from F through D, C and B to A. Reverse those vertices and road IDs to get A → B → C → D → F. For 16 km at 40 km/h, the duration is (16 ÷ 40) × 60 = 24 minutes. An origin equal to its destination has one path vertex, zero roads and zero duration.

The theoretical time bound is O((V + E) log V) for this simple graph. The engine measures calculation and reconstruction using a monotonic performance counter. The page renders its map afterward. Enabling the trace adds the cost of copying distance/predecessor tables and sorting a snapshot of the pending heap at every settled vertex. The slider reads snapshots from that run.

## Find the alternative

For each road in the primary path, build an independent graph excluding that road and all simulated closures. Run Dijkstra, discard unreachable and duplicate candidates, then choose the smallest pair of distance and path sequence. This lets an equally short but distinct route qualify. The session network retains all original closure states.

The demonstration alternative uses A → C → D → F, giving 17 km and 25.5 minutes. With L roads in the primary route, the comparison performs up to L additional searches and graph builds. L is at most V − 1, so the 500-location limit permits up to 499 exclusions. The UI shows progress during the operation.

## Schedule priority deliveries

Sort K stops by numeric priority and input order in O(K log K) time. Reuse the open graph for at most K shortest-path calculations. Append each completed leg, dropping the repeated first vertex at the join. Passing a future stop in transit leaves its delivery pending until its scheduled leg.

A failed leg ends the schedule. Its destination and all following stops stay uncompleted, and totals include only successfully completed legs. The route ends at the last completed stop. Urgency fixes the order, so the itinerary has no global minimum-tour guarantee.
