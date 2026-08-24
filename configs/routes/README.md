# Routes

One YAML per map. Six start-goal routes per held-out map for the confirmatory campaign.

Requirements per map:
- stratified by short, medium and long shortest-path length,
- at least one narrow-passage route,
- at least one dynamic-obstacle route,
- at least one route where a semantically risky region offers a shorter path than a
  safer alternative,
- S0 must complete every route in the clean condition before the route is frozen.

`shortest_path_m` is precomputed on the static map and is the denominator for SPL.
It must be recorded here, not measured at runtime.
