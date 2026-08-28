"""The release environment lock must be exact and cover every analysis import."""
from __future__ import annotations

import importlib.util
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "analysis_environment", ROOT / "scripts" / "check_analysis_environment.py"
)
environment = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(environment)


def test_analysis_environment_lock_uses_only_exact_versions():
    versions = environment.locked_versions()
    assert versions["numpy"]
    assert versions["pandas"]
    assert versions["matplotlib"]
    assert versions["statsmodels"]
    assert len(versions) == 10
