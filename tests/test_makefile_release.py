"""Release entry points must preserve immutable campaign scope."""
from __future__ import annotations

import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_make_analyse_is_hard_scoped_to_confirmatory_manifest():
    makefile = (ROOT / "Makefile").read_text()
    assert "CONFIRMATORY_MANIFEST ?= manifests/confirmatory.csv" in makefile
    analyse = makefile.split("\nanalyse:\n", 1)[1].split("\n\ntest:", 1)[0]
    assert "02_compute_metrics.py" in analyse
    assert "--manifest $(CONFIRMATORY_MANIFEST)" in analyse
