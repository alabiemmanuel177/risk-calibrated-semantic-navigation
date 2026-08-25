import pathlib
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "experiment_controller"))

from experiment_controller.run_episode import load_system_config, write_episode_params  # noqa: E402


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
        assert layer["lambda_u"] == 0.0  # uncertainty is already present in risk_grid
        assert layer["max_cost"] == 252
        expected_topic = (
            "/semantic/risk_grid_odom" if name == "local_costmap"
            else "/semantic/risk_grid"
        )
        assert layer["risk_grid_topic"] == expected_topic


def test_s0_does_not_get_semantic_layer(tmp_path):
    system = yaml.safe_load((ROOT / "configs/systems/s0.yaml").read_text())
    path = write_episode_params(ROOT / "configs/nav2/nav2_common.yaml",
                                tmp_path / "params.yaml", 0, 0, 0, system)
    spec = yaml.safe_load(path.read_text())
    for name in ("local_costmap", "global_costmap"):
        params = spec[name][name]["ros__parameters"]
        assert "semantic_risk_layer" not in params["plugins"]


def test_s4_inherits_complete_s3_treatment_config():
    system = load_system_config(ROOT / "configs/systems/s4.yaml")
    assert system["system_id"] == "S4"
    assert system["perception"]["enabled"] is True
    assert system["uncertainty"]["method"] == "deep_ensemble"
    assert system["risk"]["lambda_u"] == 0.25
    assert system["recovery"]["uncertainty_triggered"] is True


def test_episode_launches_live_perception_and_preflights_outputs():
    source = (
        ROOT / "src/experiment_controller/experiment_controller/run_episode.py"
    ).read_text()
    assert '"semantic_perception", "live_risk_node"' in source
    assert "preflight.SEMANTIC_OUTPUTS" in source
    assert source.index('"semantic_perception", "live_risk_node"') < source.index(
        "# --- 5. START LOGGING BEFORE THE GOAL"
    )


def test_episode_waits_for_active_bt_navigator_before_goal_dispatch():
    """Action discovery alone is insufficient while the lifecycle node is inactive."""
    source = (
        ROOT / "src/experiment_controller/experiment_controller/run_episode.py"
    ).read_text()
    assert '"/bt_navigator/get_state"' in source
    assert source.index('"/bt_navigator/get_state"') < source.index(
        "# --- 5. START LOGGING BEFORE THE GOAL"
    )
