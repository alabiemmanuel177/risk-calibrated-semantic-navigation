"""Validation rules for the G5 component pilot."""
from __future__ import annotations

import math

KEY = ("system_id", "condition", "severity", "scene_id")


def validate_component_rows(rows, expected=180):
    problems = []
    if len(rows) != expected:
        problems.append(f"expected {expected} rows, found {len(rows)}")
    seen = set()
    numeric = ("miou", "ece", "nll", "brier", "mean_uncertainty",
               "mean_risk", "latency_ms")
    for i, row in enumerate(rows):
        key = tuple(str(row[k]) for k in KEY)
        if key in seen:
            problems.append(f"duplicate treatment cell {key}")
        seen.add(key)
        if str(row.get("hard_obstacle_preserved", "")).lower() != "true":
            problems.append(f"hard obstacle safety failed at {key}")
        if str(row.get("risk_monotonic", "")).lower() != "true":
            problems.append(f"risk monotonicity failed at {key}")
        for field in numeric:
            try:
                if not math.isfinite(float(row[field])):
                    raise ValueError
            except (KeyError, TypeError, ValueError):
                problems.append(f"non-finite {field} at {key}")
    return problems
