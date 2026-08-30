#!/usr/bin/env python3
"""Convert human-reviewed bridge detections to Research 3 calibration samples."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.landmark_bridge import finalize_human_calibration_rows  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewed", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.reviewed.read_text().splitlines() if line.strip()]
    output = finalize_human_calibration_rows(rows)
    serialized = "".join(json.dumps(row, sort_keys=True) + "\n" for row in output)
    if args.output.exists():
        if args.output.read_text() != serialized:
            raise ValueError(f"refusing to overwrite differing calibration samples: {args.output}")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(serialized)
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
