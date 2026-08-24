from rcn.pilot import validate_component_rows


def row(**changes):
    base = dict(system_id="S3", condition="camera", severity=1, scene_id=0,
                miou=0.7, ece=0.1, nll=0.4, brier=0.2,
                mean_uncertainty=0.2, mean_risk=0.3, latency_ms=5.0,
                hard_obstacle_preserved=True, risk_monotonic=True)
    base.update(changes)
    return base


def test_valid_fixture_passes():
    assert validate_component_rows([row()], expected=1) == []


def test_duplicate_fixture_is_detected():
    problems = validate_component_rows([row(), row()], expected=2)
    assert any("duplicate" in p for p in problems)


def test_hard_obstacle_corruption_is_detected():
    problems = validate_component_rows([row(hard_obstacle_preserved=False)], expected=1)
    assert any("hard obstacle" in p for p in problems)
