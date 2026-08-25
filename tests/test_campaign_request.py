"""Regression checks for immutable-manifest request construction."""
import pathlib
import subprocess
import sys
import threading
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "experiment_controller"))

from experiment_controller.run_campaign import (  # noqa: E402
    episode_command,
    request_from_row,
    run_parallel,
    worker_environment,
)
from experiment_controller.run_episode import (  # noqa: E402
    _parse_rocm_product_csv, source_tree_dirty,
)


def test_episode_request_requires_the_manifest_route_id():
    request = request_from_row({
        "system_id": "S3", "map_id": "val_00", "route_id": "val_00_r0",
        "shift_family": "lighting", "severity": "1", "seed": "0",
        "shift_params_json": "{}",
    }, ROOT / "results" / "shift_validation" / "raw")
    assert request.route_id == "val_00_r0"
    assert pathlib.Path(request.map_dir) == ROOT / "data" / "validation" / "val_00"


def test_parallel_workers_have_disjoint_middleware_and_logs():
    environments = [worker_environment(index, 60, "pilot") for index in range(6)]
    assert {env["ROS_DOMAIN_ID"] for env in environments} == {
        "60", "61", "62", "63", "64", "65",
    }
    assert len({env["GZ_PARTITION"] for env in environments}) == 6
    assert len({env["RCN_WORKER_ID"] for env in environments}) == 6
    assert len({env["ROS_LOG_DIR"] for env in environments}) == 6
    assert len({env["GZ_HOMEDIR"] for env in environments}) == 6


def test_subprocess_command_preserves_manifest_identity():
    row = {
        "system_id": "S3", "map_id": "val_00", "route_id": "val_00_r0",
        "shift_family": "camera", "severity": "3", "seed": "1",
        "shift_params_json": '{"family":"camera","seed":1,"severity":3}',
    }
    command = episode_command(row, ROOT / "results" / "raw")
    assert command[command.index("--route") + 1] == "val_00_r0"
    assert command[command.index("--seed") + 1] == "1"
    assert command[command.index("--expected-shift-params-json") + 1] == row["shift_params_json"]


def test_parallel_queue_claims_each_row_once(tmp_path, monkeypatch):
    seen = []
    lock = threading.Lock()

    def fake_run(command, **_kwargs):
        with lock:
            seen.append((command[command.index("--route") + 1],
                         command[command.index("--seed") + 1]))
        return subprocess.CompletedProcess(command, 0, "wrote fake.csv\n", "")

    monkeypatch.setattr("experiment_controller.run_campaign.subprocess.run", fake_run)
    monkeypatch.setenv("RCN_MANIFEST_HASH", "manifest")
    rows = [{
        "system_id": "S3", "map_id": "val_00", "route_id": f"val_00_r{i % 2}",
        "shift_family": "clean", "severity": "0", "seed": str(i),
        "shift_params_json": "{}",
    } for i in range(9)]
    assert run_parallel(rows, tmp_path, workers=6, domain_base=60, campaign="pilot") == 0
    assert len(seen) == 9
    assert len(set(seen)) == 9


def test_provenance_dirty_check_excludes_only_append_only_ledger(monkeypatch):
    calls = []

    def clean_status(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0, stdout="")

    monkeypatch.setattr(
        "experiment_controller.run_episode.subprocess.run", clean_status,
    )
    assert source_tree_dirty() is False
    command, kwargs = calls.pop()
    assert command == [
        "git", "status", "--porcelain=v1", "--untracked-files=all", "--", ".",
        ":(exclude)results/exclusions.log",
    ]
    assert kwargs["cwd"] == ROOT

    monkeypatch.setattr(
        "experiment_controller.run_episode.subprocess.run",
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=0, stdout=" M configs/systems/s3.yaml\n",
        ),
    )
    assert source_tree_dirty() is True

    monkeypatch.setattr(
        "experiment_controller.run_episode.subprocess.run",
        lambda *_args, **_kwargs: SimpleNamespace(returncode=128, stdout=""),
    )
    assert source_tree_dirty() is True


def test_rocm_gpu_provenance_parses_a_device_row_not_the_header():
    output = (
        "device,Card Series,Card Model,Card Vendor,Card SKU,Subsystem ID,"
        "Device Rev,Node ID,GUID,GFX Version\n"
        "card0,N/A,0x7551,Advanced Micro Devices Inc. [AMD/ATI],G287BP00,"
        "0x0626,0xc0,1,48578,gfx1201\n"
    )
    assert _parse_rocm_product_csv(output) == \
        "Advanced Micro Devices Inc. [AMD/ATI] G287BP00 (gfx1201)"
    assert _parse_rocm_product_csv(output.splitlines()[0] + "\n") is None
