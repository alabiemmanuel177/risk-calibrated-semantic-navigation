"""Regression checks for immutable-manifest request construction."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "experiment_controller"))

from experiment_controller.run_campaign import request_from_row  # noqa: E402


def test_episode_request_requires_the_manifest_route_id():
    request = request_from_row({
        "system_id": "S3", "map_id": "val_00", "route_id": "val_00_r0",
        "shift_family": "lighting", "severity": "1", "seed": "0",
        "shift_params_json": "{}",
    }, ROOT / "results" / "shift_validation" / "raw")
    assert request.route_id == "val_00_r0"
    assert pathlib.Path(request.map_dir) == ROOT / "data" / "validation" / "val_00"
