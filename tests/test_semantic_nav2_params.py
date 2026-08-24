import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "experiment_controller"))

from experiment_controller.run_episode import write_episode_params  # noqa: E402


def test_semantic_layer_is_inserted_before_inflation_and_configured(tmp_path):
    system = yaml.safe_load((ROOT / "configs/systems/s3.yaml").read_text())
    path = write_episode_params(ROOT / "configs/nav2/nav2_common.yaml",
                                tmp_path / "params.yaml", 0, 0, 0, system)
    spec = yaml.safe_load(path.read_text())
    for name in ("local_costmap", "global_costmap"):
        params = spec[name][name]["ros__parameters"]
        assert params["plugins"].index("semantic_risk_layer") \
            < params["plugins"].index("inflation_layer")
        layer = params["semantic_risk_layer"]
        assert layer["plugin"] == "risk_costmap_layer::RiskLayer"
        assert layer["lambda_u"] == 0.25
        assert layer["max_cost"] == 252


def test_s0_does_not_get_semantic_layer(tmp_path):
    system = yaml.safe_load((ROOT / "configs/systems/s0.yaml").read_text())
    path = write_episode_params(ROOT / "configs/nav2/nav2_common.yaml",
                                tmp_path / "params.yaml", 0, 0, 0, system)
    spec = yaml.safe_load(path.read_text())
    for name in ("local_costmap", "global_costmap"):
        params = spec[name][name]["ros__parameters"]
        assert "semantic_risk_layer" not in params["plugins"]
