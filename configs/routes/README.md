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

`map_hash` is SHA-256 over the literal filename and bytes of `map.yaml`, followed by
the literal filename and bytes of `map.pgm`. Record and verify it with:

```bash
python3 scripts/validate_map_splits.py --write-hashes
```

Setting `frozen: true` is guarded separately. The validator refuses to freeze a map if
any route lacks `s0_clean_verified: true`:

```bash
python3 scripts/validate_map_splits.py --split validation --freeze
```

The protected test split must not be frozen by bypassing this guard. Its clean S0
eligibility procedure must be reconciled with `data/test/DO-NOT-TUNE.md` and recorded
before G6; no treatment result may be inspected during that procedure.
