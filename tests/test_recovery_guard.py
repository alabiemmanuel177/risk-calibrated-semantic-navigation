import json
import os
import pathlib
import subprocess


REPO = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = REPO / "ops" / "rcn-confirmatory-recover.sh"


def run_guard(tmp_path: pathlib.Path, kernel_text: str, *, now: int = 2_000_000,
              history: tuple[int, ...] = (), missing_kernel_log: bool = False):
    state = tmp_path / "state"
    state.mkdir()
    armed = state / "armed"
    armed.touch()
    (state / "reboot-history").write_text("".join(f"{stamp}\n" for stamp in history))
    kernel = tmp_path / "kernel.log"
    if not missing_kernel_log:
        kernel.write_text(kernel_text)
    events = tmp_path / "events.jsonl"
    env = os.environ.copy()
    env.update({
        # Match the minimal non-interactive systemd/SSH path. In particular, the
        # recovery guard must not rely on the agent-only ripgrep installation.
        "PATH": "/usr/bin:/bin",
        "RCN_RECOVERY_STATE_DIR": str(state),
        "RCN_RECOVERY_EVENTS_FILE": str(events),
        "RCN_KERNEL_LOG_FILE": str(kernel),
        "RCN_RECOVERY_NOW": str(now),
        "RCN_RECOVERY_DRY_RUN": "1",
    })
    completed = subprocess.run(["bash", str(SCRIPT)], env=env, text=True,
                               capture_output=True, check=False)
    event = json.loads(events.read_text().strip())
    return completed, armed.exists(), event


def test_recovery_guard_has_no_ripgrep_dependency():
    assert not any(line.lstrip().startswith("rg ") for line in SCRIPT.read_text().splitlines())


def test_kernel_scan_failure_is_not_recorded_as_no_gpu_failure(tmp_path):
    completed, armed, event = run_guard(tmp_path, "", missing_kernel_log=True)
    assert completed.returncode == 1
    assert not armed
    assert event["action"] == "suppressed"
    assert event["reason"] == "recovery_kernel_scan_failed"


def test_normal_failure_disarms_without_reboot(tmp_path):
    completed, armed, event = run_guard(tmp_path, "ordinary process failure\n")
    assert completed.returncode == 0
    assert not armed
    assert event["action"] == "stopped"


def test_unrecovered_gpu_failure_requests_bounded_reboot(tmp_path):
    completed, armed, event = run_guard(
        tmp_path, "amdgpu: GPU Recovery Failed: -62\n"
    )
    assert completed.returncode == 0
    assert armed
    assert event["action"] == "reboot_requested"


def test_reboot_limit_disarms(tmp_path):
    now = 2_000_000
    history = tuple(now - offset for offset in (4000, 3000, 2000, 1000))
    completed, armed, event = run_guard(
        tmp_path, "amdgpu: ASIC reset failed with error -62\n", now=now,
        history=history,
    )
    assert completed.returncode == 0
    assert not armed
    assert event["action"] == "suppressed"
    assert event["reason"] == "gpu_reboot_limit_reached"
