"""Release entry points must preserve immutable campaign scope."""
from __future__ import annotations

import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_make_analyse_is_hard_scoped_to_confirmatory_manifest():
    makefile = (ROOT / "Makefile").read_text()
    assert "CONFIRMATORY_MANIFEST ?= manifests/confirmatory.csv" in makefile
    analyse = makefile.split("\nanalyse:\n", 1)[1].split("\n\ntest:", 1)[0]
    assert "02_compute_metrics.py" in analyse
    assert "check_analysis_environment.py" in analyse
    assert "--manifest $(CONFIRMATORY_MANIFEST)" in analyse
    assert "01_validate_logs.py" in analyse
    assert "09_audit_campaign.py" in analyse
    assert "13_failure_taxonomy.py" in analyse
    assert "--interruptions $(CONFIRMATORY_INTERRUPTION_DECLARATIONS)" in analyse
    assert "14_confirmatory_h1.py" in analyse
    assert "15_confirmatory_navigation.py" in analyse
    assert "16_make_confirmatory_table.py" in analyse
    assert "03_fit_models.py" not in analyse


def test_readme_documents_clean_clone_release_verification():
    readme = (ROOT / "README.md").read_text()
    assert "requirements-analysis.lock.txt" in readme
    assert "make analyse" in readme
    assert "verify_release_reproduction.py" in readme
    assert "release_data_inventory.json" in readme
