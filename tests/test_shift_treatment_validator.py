"""Regression checks for evaluation-label-aware treatment integrity."""
import importlib.util
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "shift_treatment_validator", ROOT / "analysis" / "08_validate_shift_treatments.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_evaluation_label_plugins_do_not_count_as_physical_geometry(tmp_path):
    base = tmp_path / "base.sdf"
    labelled = tmp_path / "labelled.sdf"
    changed = tmp_path / "changed.sdf"
    base.write_text(
        '<sdf><world name="default"><model name="wall"><link name="link"/>'
        '</model></world></sdf>'
    )
    labelled.write_text(
        '<sdf><world name="default"><model name="wall"><link name="link"/>'
        '<plugin filename="gz-sim-label-system" name="label"><label>1</label>'
        '</plugin></model></world></sdf>'
    )
    changed.write_text(
        '<sdf><world name="default"><model name="wall"><pose>1 0 0 0 0 0</pose>'
        '<link name="link"/></model></world></sdf>'
    )
    assert MODULE._physical_world(base) == MODULE._physical_world(labelled)
    assert MODULE._physical_world(base) != MODULE._physical_world(changed)
