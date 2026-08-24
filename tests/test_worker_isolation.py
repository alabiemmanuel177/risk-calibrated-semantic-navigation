"""Worker-specific orphan cleanup must never target a sibling worker."""
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "experiment_controller"))

from experiment_controller.run_episode import _worker_processes  # noqa: E402


def _process(root: pathlib.Path, pid: int, command: str, worker: str):
    path = root / str(pid)
    path.mkdir()
    (path / "cmdline").write_bytes(command.encode().replace(b" ", b"\0") + b"\0")
    (path / "environ").write_bytes(f"RCN_WORKER_ID={worker}\0OTHER=x\0".encode())


def test_worker_process_discovery_is_scoped(tmp_path):
    _process(tmp_path, 100001, "/usr/bin/gz sim world.sdf", "pilot-w0")
    _process(tmp_path, 100002, "/usr/bin/gz sim world.sdf", "pilot-w1")
    _process(tmp_path, 100003, "/opt/ros/jazzy/lib/nav2_planner/planner_server", "pilot-w0")
    _process(tmp_path, 100004, "/usr/bin/unrelated", "pilot-w0")
    assert set(_worker_processes("pilot-w0", tmp_path)) == {100001, 100003}
    assert set(_worker_processes("pilot-w1", tmp_path)) == {100002}
    assert set(_worker_processes(None, tmp_path)) == {100001, 100002, 100003}
