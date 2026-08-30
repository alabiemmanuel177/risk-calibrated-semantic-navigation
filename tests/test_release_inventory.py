"""Release inventories and clean-clone comparisons use content, not host paths."""
from __future__ import annotations

import importlib.util
import json
import pathlib


ROOT = pathlib.Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


inventory_module = load(
    "release_inventory", ROOT / "scripts/build_release_inventory.py"
)
reproduction = load(
    "release_reproduction", ROOT / "scripts/verify_release_reproduction.py"
)


def test_inventory_is_path_independent_and_detects_mutation(tmp_path):
    roots = []
    for name in ("one", "two"):
        root = tmp_path / name
        (root / "nested").mkdir(parents=True)
        (root / "a.txt").write_text("alpha\n")
        (root / "nested/b.bin").write_bytes(b"beta")
        roots.append(root)
    first = inventory_module.inventory(roots[0])
    second = inventory_module.inventory(roots[1])
    assert first == second
    (roots[1] / "a.txt").write_text("changed\n")
    assert inventory_module.inventory(roots[1])["tree_sha256"] != first["tree_sha256"]


def test_reproduction_requires_every_key_artifact_to_match(tmp_path):
    reference = tmp_path / "reference"
    candidate = tmp_path / "candidate"
    for root in (reference, candidate):
        for name in reproduction.ARTIFACTS:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"same": True}) + "\n")
    assert reproduction.compare(reference, candidate)["passed"] is True
    (candidate / reproduction.ARTIFACTS[0]).write_text("different\n")
    report = reproduction.compare(reference, candidate)
    assert report["passed"] is False
    assert report["artifacts"][0]["match"] is False


def test_selected_log_inventory_ignores_other_campaigns(tmp_path):
    logs = tmp_path / "logs"
    for run_id, value in (("wanted", "yes"), ("historical", "no")):
        directory = logs / run_id
        directory.mkdir(parents=True)
        (directory / "sim.log").write_text(value)
    selected = inventory_module.selected_directory_inventory(logs, ["wanted"])
    assert selected["file_count"] == 1
    assert selected["files"][0]["path"] == "wanted/sim.log"


def test_inventory_cli_refuses_incomplete_manifest(tmp_path):
    manifest = tmp_path / "manifest.csv"
    manifest.write_text("run\n1\n2\n")
    results = tmp_path / "results"
    results.mkdir()
    (results / "only-one.csv").write_text("run_id\nonly-one\n")
    journal = tmp_path / "journal.jsonl"
    journal.write_text("")
    exclusions = tmp_path / "exclusions.log"
    exclusions.write_text("")
    logs = tmp_path / "logs"
    bags = tmp_path / "bags"
    deviations = tmp_path / "deviations.json"
    deviations.write_text(json.dumps({
        "manifest_sha256": inventory_module.sha256(manifest),
        "empty_csv_artifacts": [],
    }))
    logs.mkdir()
    bags.mkdir()
    import pytest

    with pytest.raises(SystemExit, match="complete manifest coverage"):
        inventory_module.main([
            "--manifest", str(manifest), "--results", str(results),
            "--journal", str(journal), "--exclusions", str(exclusions),
            "--logs", str(logs), "--bags", str(bags),
            "--execution-deviations", str(deviations),
            "--out", str(tmp_path / "out.json"),
        ])


def test_selected_file_inventory_keeps_empty_recovery_evidence(tmp_path):
    empty = tmp_path / "torn.csv"
    empty.write_bytes(b"")
    report = inventory_module.selected_file_inventory(tmp_path, [empty])
    assert report["file_count"] == 1
    assert report["total_bytes"] == 0
    assert report["files"][0]["path"] == "torn.csv"
