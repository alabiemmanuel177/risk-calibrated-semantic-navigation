"""Run exactly one navigation episode and write exactly one immutable summary row.

Protocol section 10:
  1. Reset simulator, robot pose, actors and RNGs.
  2. Load map, route, system, shift family and severity from the manifest.
  3. Wait for localisation convergence and required sensors.
  4. Begin logging BEFORE the goal is sent.
  5. Terminate on success, collision, timeout, planner failure or localisation failure.
  6. Write one immutable summary and retain the bag per the retention policy.

Step 4 is not a detail. If the bag starts after the goal, the opening metres of every
episode are missing and the executed-path denominator in SPL is wrong for the entire
study, in a direction that flatters the robot.

Each episode runs in its own simulator process and tears it down afterwards. That is
slower than reusing one simulator across a campaign, and it is the reason a crashed
episode cannot silently contaminate the next one.
"""
from __future__ import annotations

import argparse
import csv
import errno
import hashlib
import json
import math
import os
import pathlib
import signal
import shutil
import socket
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass

import yaml

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))

from rcn.metrics import spl as compute_spl  # noqa: E402
from rcn.schema import EpisodeSummary  # noqa: E402
from rcn.shifts import canonical_params, prepare_shifted_world  # noqa: E402

SETTLE_S = 3.0
# The episode timeout and duration_s are defined in SIMULATED seconds so that the
# outcome definition is invariant to the frozen real-time-factor pacing.  The wall
# backstop bounds a wedged simulator whose /clock has stalled: pacing never runs the
# simulator slower than half of real time on an admitted worker count, so a healthy
# episode always hits its simulated deadline first.
WALL_TIMEOUT_FACTOR = 2.0
PHYSICS_CONFIG = REPO / "configs" / "sim" / "physics.yaml"
NAV2_READY_TIMEOUT_S = 90.0
NAV2_SHUTDOWN_TIMEOUT_S = 15.0
NAV2_SHUTDOWN_SETTLE_S = 2.0
NAV2_PROCESS_EXIT_TIMEOUT_S = 8.0
SIM_BRIDGE_EXIT_TIMEOUT_S = 5.0
STACK_EXIT_TIMEOUT_S = 20.0
PREFLIGHT_TIMEOUT_S = 90.0
AMCL_TIMEOUT_S = 60.0

# Every lifecycle node launched by the pinned Jazzy nav2_bringup localization and
# navigation launch files.  Simulated time is enabled only after all of these report
# ACTIVE.  This closes an upstream rcl timer-initialisation race without changing the
# clock used by any experimental episode after its setup boundary.
NAV2_LIFECYCLE_NODES = (
    "map_server",
    "amcl",
    "controller_server",
    "smoother_server",
    "planner_server",
    "route_server",
    "behavior_server",
    "velocity_smoother",
    "collision_monitor",
    "bt_navigator",
    "waypoint_follower",
    "docking_server",
)
NAV2_PARAMETER_NODES = NAV2_LIFECYCLE_NODES + (
    "lifecycle_manager_localization",
    "lifecycle_manager_navigation",
)


@dataclass
class EpisodeRequest:
    system: str
    map_dir: str
    route_id: str
    shift_family: str
    severity: int
    seed: int
    out_dir: str
    record_bag: bool = False
    keep_bag_on_success: bool = False
    expected_shift_params_json: str | None = None


# --------------------------------------------------------------------------
# provenance
# --------------------------------------------------------------------------
def _git(*args) -> str:
    try:
        return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def source_tree_dirty() -> bool:
    """Return whether anything except the append-only exclusion ledger is dirty.

    Invalid attempts are required to append ``results/exclusions.log`` while a
    campaign is running.  Treating that protocol output as a source mutation makes
    the first invalid attempt stop every later episode.  Git's exclude pathspec keeps
    the exception exact and still considers every other tracked or untracked path.
    A failed Git query is dirty by definition so provenance checks fail closed.
    """
    try:
        result = subprocess.run(
            [
                "git", "status", "--porcelain=v1", "--untracked-files=all", "--",
                ".", ":(exclude)results/exclusions.log",
            ],
            cwd=REPO, capture_output=True, text=True, timeout=30,
        )
    except Exception:  # noqa: BLE001
        return True
    return result.returncode != 0 or bool(result.stdout.strip())


def provenance() -> dict:
    return {
        "commit_sha": _git("rev-parse", "HEAD") or "uncommitted",
        "dirty": source_tree_dirty(),
        "host": socket.gethostname(),
        "container_digest": _container_digest(),
        "ros_distro": os.environ.get("ROS_DISTRO", "unknown"),
        "gazebo_version": _gz_version(),
        "gpu": _gpu(),
    }


def _container_digest() -> str:
    cg = pathlib.Path("/proc/self/cgroup")
    if cg.exists() and "docker" in cg.read_text():
        return "docker:unknown"
    return f"native:{socket.gethostname()}"


def _gz_version() -> str:
    try:
        return subprocess.run(["gz", "sim", "--versions"], capture_output=True,
                              text=True, timeout=15).stdout.strip().splitlines()[0]
    except Exception:  # noqa: BLE001
        return "unknown"


def _gpu() -> str:
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=15,
        ).stdout.strip()
        if out:
            return out.splitlines()[0][:128]
    except Exception:  # noqa: BLE001
        pass
    # rocm-smi is intentionally not used here.  Under a wedged AMD renderer it can
    # enter uninterruptible kernel sleep, outlive subprocess' timeout, retain the DRM
    # device and make the next simulator failure worse.  lspci reads stable PCI
    # identity without opening a render node.
    try:
        out = subprocess.run(
            ["lspci", "-D", "-nn"], capture_output=True, text=True, timeout=5,
        ).stdout
        amd = [line.strip() for line in out.splitlines()
               if "AMD/ATI" in line and any(kind in line for kind in (
                   "VGA compatible controller", "Display controller", "3D controller",
               ))]
        if amd:
            return amd[0][:128]
    except Exception:  # noqa: BLE001
        pass
    return "cpu"


def _parse_rocm_product_csv(output: str) -> str | None:
    """Return the first ROCm device identity, never the CSV header."""
    rows = list(csv.DictReader(output.splitlines()))
    if not rows:
        return None
    row = rows[0]
    vendor = (row.get("Card Vendor") or "AMD").strip()
    identity = (row.get("Card SKU") or row.get("Card Model") or "unknown").strip()
    architecture = (row.get("GFX Version") or "").strip()
    return f"{vendor} {identity}{f' ({architecture})' if architecture else ''}"[:128]


def _preserve_lidar_precision(value: float | None) -> float | None:
    """Keep a valid sub-millimetre return positive in the immutable summary.

    Gazebo's frozen sensor floor is 1e-5 m. Rounding that raw measurement to four
    decimal places turns a physically valid positive return into 0.0, which both loses
    the censoring information and violates the result schema.
    """
    return float(value) if value is not None else None


def _bag_paths(run_id: str) -> tuple[pathlib.Path, pathlib.Path]:
    """Return active storage and repository-visible archive paths for a bag."""
    archive = REPO / "results" / "bags" / run_id
    external = os.environ.get("RCN_BAG_ROOT")
    if not external:
        return archive, archive
    root = pathlib.Path(external)
    if not root.is_absolute() or root == pathlib.Path("/"):
        raise ValueError("RCN_BAG_ROOT must be an absolute non-root directory")
    return root / run_id, archive


def _bag_retained_path(run_id: str, active: pathlib.Path) -> pathlib.Path:
    """Return the durable failure-bag path, optionally separate from active scratch."""
    external = os.environ.get("RCN_BAG_ARCHIVE_ROOT")
    if not external:
        return active
    if not os.environ.get("RCN_BAG_ROOT"):
        raise ValueError("RCN_BAG_ARCHIVE_ROOT requires an active RCN_BAG_ROOT")
    root = pathlib.Path(external)
    if not root.is_absolute() or root == pathlib.Path("/"):
        raise ValueError("RCN_BAG_ARCHIVE_ROOT must be an absolute non-root directory")
    return root / run_id


def _archive_failure_bag(active: pathlib.Path, retained: pathlib.Path) -> None:
    """Move a closed failure bag to durable storage, atomically at the destination."""
    if active == retained:
        return
    retained.parent.mkdir(parents=True, exist_ok=True)
    if retained.exists() or retained.is_symlink():
        raise FileExistsError(f"refusing to replace retained failure bag {retained}")
    try:
        os.replace(active, retained)
        return
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise

    partial = retained.with_name(f".{retained.name}.partial")
    if partial.exists() or partial.is_symlink():
        raise FileExistsError(f"incomplete failure-bag archive already exists: {partial}")
    shutil.copytree(active, partial)
    os.replace(partial, retained)
    shutil.rmtree(active)


def _sha256_file(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "missing"


def _config_hash(system_cfg: pathlib.Path) -> str:
    parts = [_sha256_file(path) for path in system_config_chain(system_cfg)] + [
             _sha256_file(REPO / "configs" / "nav2" / "nav2_common.yaml"),
             _sha256_file(REPO / "configs" / "ontology.yaml")]
    return hashlib.sha256("".join(parts).encode()).hexdigest()


def _deep_merge(parent: dict, child: dict) -> dict:
    result = dict(parent)
    for key, value in child.items():
        if key == "extends":
            continue
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def system_config_chain(
    path: pathlib.Path, seen: set[pathlib.Path] | None = None,
) -> list[pathlib.Path]:
    """Return parent-first config files, rejecting inheritance cycles."""
    path = path.resolve()
    seen = set() if seen is None else seen
    if path in seen:
        raise ValueError(f"system config inheritance cycle at {path}")
    seen.add(path)
    config = yaml.safe_load(path.read_text())
    if not config.get("extends"):
        return [path]
    parent = pathlib.Path(config["extends"])
    parent = parent if parent.is_absolute() else REPO / parent
    return system_config_chain(parent, seen) + [path]


def load_system_config(path: pathlib.Path) -> dict:
    result: dict = {}
    for config_path in system_config_chain(path):
        result = _deep_merge(result, yaml.safe_load(config_path.read_text()))
    return result


def load_physics_config() -> dict | None:
    """Return the frozen simulation pacing, or None for stock real-time pacing."""
    if not PHYSICS_CONFIG.exists():
        return None
    spec = yaml.safe_load(PHYSICS_CONFIG.read_text()) or {}
    step = float(spec["max_step_size"])
    factor = float(spec["real_time_factor"])
    if step <= 0:
        raise ValueError("max_step_size must be positive")
    if factor < 0:
        raise ValueError("real_time_factor must be >= 0 (0 means unthrottled)")
    return {"max_step_size": step, "real_time_factor": factor}


def _sim_now_s(monitor) -> float:
    """The monitor's simulated clock, in seconds."""
    return monitor.get_clock().now().nanoseconds * 1e-9


def episode_deadline_reached(sim_elapsed_s: float, wall_elapsed_s: float,
                             timeout_s: float) -> bool:
    """Terminal deadline: simulated timeout, with a wall backstop for a stalled sim."""
    return (sim_elapsed_s >= timeout_s
            or wall_elapsed_s >= WALL_TIMEOUT_FACTOR * timeout_s)


def make_monitor_executor():
    """The evaluation monitor's executor.

    Profiling under six-worker paced load showed the largest single CPU consumer
    was not simulation or navigation but rclpy's SingleThreadedExecutor rebuilding
    its wait set for every message across the monitor's high-rate evaluation
    subscriptions.  The C++-backed EventsExecutor removes that per-message cost.
    It is experimental in Jazzy, so fall back cleanly when absent; the choice is
    recorded in the controller log for provenance.
    """
    try:
        from rclpy.experimental.events_executor import EventsExecutor
        return EventsExecutor()
    except ImportError:
        from rclpy.executors import SingleThreadedExecutor
        return SingleThreadedExecutor()


def nav2_bringup_ready(nav_client, monitor, timeout_s: float) -> str | None:
    """Return None when Nav2 is fully up, else which bringup stage failed.

    A transient DDS service failure during lifecycle configuration can abort an
    otherwise healthy bringup (observed once in the v1.22 verification:
    `behavior_server/get_state async_send_request failed` while the node was alive
    and configuring).  The caller may relaunch Nav2 exactly once; this predicate
    keeps the three-stage order frozen: action server, lifecycle set, sim time.
    """
    if not nav_client.wait_for_server(timeout_sec=timeout_s):
        return "navigate_to_pose action server never appeared"
    if not wait_for_nav2_active(monitor, timeout_s):
        return "Nav2 lifecycle set did not become active"
    if not enable_nav2_sim_time(monitor, timeout_s):
        return "Nav2 simulated-time activation failed"
    return None


# --------------------------------------------------------------------------
# process management
# --------------------------------------------------------------------------
# Matched against full command lines. Deliberately generic: an explicit list of node
# names silently stops covering a node the moment upstream adds one. An earlier version
# named twelve nav2 nodes and omitted route_server, waypoint_follower, collision_monitor
# and opennav_docking, so four orphans survived every episode. The next episode's
# lifecycle manager then found a stale route_server already registered, failed to
# transition it, and aborted the entire navigation bringup 0.3 s after launch. Sixteen
# of eighteen episodes were lost to it.
ORPHAN_PATTERNS = (
    "/opt/ros/jazzy/lib/nav2_",
    "/opt/ros/jazzy/lib/opennav_",
    "/opt/ros/jazzy/lib/ros_gz_bridge/",
    # ros_gz_sim/create polls for the world list and never exits if the simulator is
    # unreachable. Two of these survived nine hours of debugging before anyone noticed,
    # because the sweep listed the bridge but not the spawner.
    "/opt/ros/jazzy/lib/ros_gz_sim/",
    "/opt/ros/jazzy/lib/robot_state_publisher/",
    "/semantic_perception/lib/semantic_perception/",
    "gz sim",
)


def _worker_processes(worker_id: str | None = None,
                      proc_root: pathlib.Path = pathlib.Path("/proc")) -> list[int]:
    """Return matching process IDs, optionally restricted by inherited worker ID."""
    matches = []
    for entry in proc_root.iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            command = (entry / "cmdline").read_bytes().replace(b"\0", b" ").decode(
                errors="replace"
            )
            if not any(pattern in command for pattern in ORPHAN_PATTERNS):
                continue
            if worker_id is not None:
                environment = (entry / "environ").read_bytes().split(b"\0")
                marker = f"RCN_WORKER_ID={worker_id}".encode()
                if marker not in environment:
                    continue
            matches.append(int(entry.name))
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
    return matches


def sweep_orphans() -> None:
    """Kill this worker's stale stack, or every stack in legacy serial mode."""
    worker_id = os.environ.get("RCN_WORKER_ID")
    for pid in _worker_processes(worker_id):
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def orphan_count() -> int:
    return len(_worker_processes(os.environ.get("RCN_WORKER_ID")))


def write_episode_params(template: pathlib.Path, dest: pathlib.Path,
                         x: float, y: float, yaw: float,
                         system: dict | None = None) -> pathlib.Path:
    """Copy the Nav2 parameters and seed AMCL's initial pose for this episode.

    Only amcl.set_initial_pose and amcl.initial_pose are touched. Every other value is
    exactly the frozen configuration, so the episode still runs the same navigation
    system that every other episode runs.
    """
    spec = yaml.safe_load(template.read_text())
    amcl = spec.setdefault("amcl", {}).setdefault("ros__parameters", {})
    amcl["set_initial_pose"] = True
    amcl["initial_pose"] = {"x": x, "y": y, "z": 0.0, "yaw": yaw}
    if system and system.get("costmap", {}).get("semantic_layer_enabled"):
        risk = system.get("risk", {})
        smoothing = risk.get("temporal_smoothing", {})
        for costmap_name in ("local_costmap", "global_costmap"):
            params = spec[costmap_name][costmap_name]["ros__parameters"]
            plugins = params["plugins"]
            if "semantic_risk_layer" not in plugins:
                inflation_index = plugins.index("inflation_layer")
                plugins.insert(inflation_index, "semantic_risk_layer")
            params["semantic_risk_layer"] = {
                "plugin": "risk_costmap_layer::RiskLayer",
                "enabled": True,
                # The live publisher already folds normalized ensemble disagreement
                # into /semantic/risk_grid. Applying lambda_u here counts it twice.
                "lambda_u": 0.0,
                "lambda_a": float(risk.get("lambda_a") or 0.0),
                "smoothing_alpha": float(smoothing.get("alpha") or 1.0),
                "decay_half_life_s": float(smoothing.get("decay_half_life_s") or 0.0),
                "max_cost": int((risk.get("cost_range") or [0, 252])[1]),
                "risk_grid_topic": (
                    "/semantic/risk_grid_odom" if costmap_name == "local_costmap"
                    else "/semantic/risk_grid"
                ),
            }
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(yaml.safe_dump(spec, sort_keys=False))
    return dest


def simulation_launch_command(map_id: str, start: dict,
                              world_path: pathlib.Path | None = None) -> list[str]:
    """Build the simulator command for the same world as the navigation map.

    World selection must be explicit.  ``sim.launch.py`` defaults to ``dev_00``;
    omitting this argument makes validation episodes drive in the development world
    while AMCL and Nav2 use a validation map.  The stack still launches and initially
    localises at the seeded pose, so the mismatch otherwise presents later as AMCL
    drift, planner failure, or false arrival.
    """
    command = [
        "ros2", "launch", "simulation_worlds", "sim.launch.py",
        f"world:={map_id}",
        f"x_pose:={start['x']}",
        f"y_pose:={start['y']}",
        f"yaw:={start.get('yaw', 0.0)}",
    ]
    if world_path is not None:
        command.append(f"world_path:={world_path.resolve()}")
    return command


def _descendant_pids_matching(parent_pid: int, token: str) -> list[int]:
    """Return live descendants whose command line contains ``token``."""
    pending = [parent_pid]
    seen = {parent_pid}
    matches = []
    while pending:
        pid = pending.pop()
        children = pathlib.Path(f"/proc/{pid}/task/{pid}/children")
        try:
            child_pids = [int(value) for value in children.read_text().split()]
        except (FileNotFoundError, PermissionError, ValueError):
            continue
        for child_pid in child_pids:
            if child_pid in seen:
                continue
            seen.add(child_pid)
            pending.append(child_pid)
            try:
                command = pathlib.Path(f"/proc/{child_pid}/cmdline").read_bytes()
                command_text = command.replace(b"\0", b" ").decode(errors="replace")
            except (FileNotFoundError, PermissionError):
                continue
            if token in command_text:
                matches.append(child_pid)
    return sorted(matches)


def shutdown_sim_bridges(parent_pid: int, timeout_s: float) -> tuple[int, int]:
    """Stop simulator parameter bridges while Gazebo transport is still alive."""
    bridge_pids = _descendant_pids_matching(parent_pid, "parameter_bridge")
    for pid in bridge_pids:
        try:
            os.kill(pid, signal.SIGINT)
        except ProcessLookupError:
            pass

    deadline = time.monotonic() + timeout_s
    pending = set(bridge_pids)
    while pending and time.monotonic() < deadline:
        pending = {pid for pid in pending if pathlib.Path(f"/proc/{pid}").exists()}
        if pending:
            time.sleep(0.1)
    return len(bridge_pids), len(bridge_pids) - len(pending)


class Stack:
    """Owns every subprocess an episode starts, and guarantees they die with it."""

    def __init__(self, log_dir: pathlib.Path):
        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.procs: list[tuple[str, subprocess.Popen]] = []
        self.teardown_diagnostics = {
            "bridge_found": 0,
            "bridge_disappeared_after_signal": 0,
            "forced_kill_count": 0,
        }

    def launch(self, name: str, cmd: list[str]) -> subprocess.Popen:
        log = (self.log_dir / f"{name}.log").open("a")
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, start_new_session=True)
        self.procs.append((name, p))
        return p

    def restart_component(self, name: str, cmd: list[str],
                          exit_timeout_s: float) -> subprocess.Popen:
        """Tear down one named launch completely and start it afresh.

        Used only before goal dispatch, for the bounded Nav2 bringup retry.  The
        whole process group is killed after the SIGINT grace so no stale lifecycle
        node can survive into the relaunched set.
        """
        kept = []
        for existing_name, p in self.procs:
            if existing_name != name:
                kept.append((existing_name, p))
                continue
            if p.poll() is None:
                try:
                    os.kill(p.pid, signal.SIGINT)
                except Exception:  # noqa: BLE001
                    pass
                deadline = time.time() + exit_timeout_s
                while p.poll() is None and time.time() < deadline:
                    time.sleep(0.2)
            if p.poll() is None:
                try:
                    os.killpg(os.getpgid(p.pid), signal.SIGKILL)
                except Exception:  # noqa: BLE001
                    pass
        self.procs = kept
        return self.launch(name, cmd)

    def shutdown(self) -> dict[str, int]:
        simulator_procs = []
        nav2_procs = []
        for name, p in reversed(self.procs):
            if name == "sim":
                simulator_procs.append(p)
                continue
            if p.poll() is not None:
                continue
            try:
                # Signal only ros2 launch.  It coordinates one SIGINT to each child.
                # A process-group SIGINT reaches children directly and launch then
                # forwards a second SIGINT, producing intermittent exit -2 reports.
                os.kill(p.pid, signal.SIGINT)
            except Exception:  # noqa: BLE001
                pass
            if name == "nav2":
                nav2_procs.append(p)

        # Keep simulation clock and transport alive until Nav2 has completed the
        # SIGINT path.  Stopping Gazebo in the same signal loop reproducibly makes
        # ros2 launch classify all 14 otherwise-clean Nav2 exits as signal deaths.
        # The staged order matches the six-worker diagnostic that exited cleanly.
        nav2_deadline = time.time() + NAV2_PROCESS_EXIT_TIMEOUT_S
        for p in nav2_procs:
            while p.poll() is None and time.time() < nav2_deadline:
                time.sleep(0.2)

        for p in simulator_procs:
            if p.poll() is not None:
                continue
            bridge_count, disappeared_bridge_count = shutdown_sim_bridges(
                p.pid, SIM_BRIDGE_EXIT_TIMEOUT_S
            )
            self.teardown_diagnostics["bridge_found"] += bridge_count
            self.teardown_diagnostics[
                "bridge_disappeared_after_signal"
            ] += disappeared_bridge_count
            with (self.log_dir / "controller.log").open("a") as fh:
                fh.write(
                    "sim bridge shutdown "
                    f"found={bridge_count} "
                    f"disappeared_after_signal={disappeared_bridge_count}\n"
                )
            try:
                os.kill(p.pid, signal.SIGINT)
            except Exception:  # noqa: BLE001
                pass

        deadline = time.time() + STACK_EXIT_TIMEOUT_S
        for _, p in self.procs:
            while p.poll() is None and time.time() < deadline:
                time.sleep(0.2)
        for name, p in self.procs:
            if p.poll() is None:
                self.teardown_diagnostics["forced_kill_count"] += 1
                try:
                    os.killpg(os.getpgid(p.pid), signal.SIGKILL)
                except Exception:  # noqa: BLE001
                    pass
        sweep_orphans()
        self.procs.clear()
        return dict(self.teardown_diagnostics)


# --------------------------------------------------------------------------
# route and config
# --------------------------------------------------------------------------
def load_route(map_dir: pathlib.Path, route_id: str) -> dict:
    map_id = map_dir.name
    spec_path = REPO / "configs" / "routes" / f"{map_id}.yaml"
    if not spec_path.exists():
        raise SystemExit(f"no route definition at {spec_path}")
    spec = yaml.safe_load(spec_path.read_text())
    if spec.get("map_id") != map_id:
        raise SystemExit(
            f"route definition {spec_path} declares map_id={spec.get('map_id')!r}, "
            f"but the requested map directory is {map_id!r}"
        )
    candidates = (spec.get("routes") or []) + (spec.get("replacement_routes") or [])
    for r in candidates:
        if r["route_id"] == route_id:
            return {**r, "_map": spec}
    raise SystemExit(f"route {route_id!r} not found in {spec_path}")


def wait_for_lifecycle_active(node, service_name: str, timeout_s: float) -> bool:
    """Wait until a ROS lifecycle node reports ACTIVE, not merely discoverable.

    An action server is created while ``bt_navigator`` is still configuring.  Action
    discovery can therefore succeed several seconds before the server will accept a
    goal.  Dispatch during that interval is a setup race, not a planner outcome.
    """
    from lifecycle_msgs.msg import State
    from lifecycle_msgs.srv import GetState

    client = node.create_client(GetState, service_name)
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        remaining = deadline - time.monotonic()
        if not client.wait_for_service(timeout_sec=min(0.5, remaining)):
            continue
        future = client.call_async(GetState.Request())
        while not future.done() and time.monotonic() < deadline:
            time.sleep(0.05)
        if future.done():
            try:
                if future.result().current_state.id == State.PRIMARY_STATE_ACTIVE:
                    return True
            except Exception:  # noqa: BLE001
                pass
        time.sleep(0.1)
    return False


def wait_for_nav2_active(node, timeout_s: float) -> bool:
    """Require the complete pinned Nav2 lifecycle set to become ACTIVE.

    Waiting only for ``bt_navigator`` is insufficient: later nodes in the lifecycle
    manager's ordered list can still be constructing action-server timers.  The single
    deadline prevents one missing node from multiplying the setup timeout.
    """
    deadline = time.monotonic() + timeout_s
    for name in NAV2_LIFECYCLE_NODES:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not wait_for_lifecycle_active(
            node, f"/{name}/get_state", remaining
        ):
            return False
    return True


def enable_nav2_sim_time(node, timeout_s: float) -> bool:
    """Enable simulated time on every Nav2 process after lifecycle activation.

    Nav2 is launched temporarily on wall time because Jazzy's C action-server path
    registers a ROS timer jump callback before publishing ``timer->impl``.  Starting
    with an active /clock subscription can therefore call that callback concurrently
    and crash a random Nav2 process.  At this boundary all action servers are fully
    constructed, while no episode logger or navigation goal exists yet.
    """
    from rclpy.parameter import Parameter
    from rclpy.parameter_client import AsyncParameterClient

    deadline = time.monotonic() + timeout_s
    for name in NAV2_PARAMETER_NODES:
        client = AsyncParameterClient(node, name)
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not client.wait_for_services(timeout_sec=remaining):
            return False
        future = client.set_parameters([Parameter("use_sim_time", value=True)])
        while not future.done() and time.monotonic() < deadline:
            time.sleep(0.05)
        if not future.done():
            return False
        try:
            results = future.result().results
            if len(results) != 1 or not results[0].successful:
                return False
        except Exception:  # noqa: BLE001
            return False
    return True


def shutdown_nav2_lifecycle(node, timeout_s: float) -> bool:
    """Deactivate Nav2 through its managers before signalling launch processes.

    Sending SIGINT to every active Nav2 process concurrently leaves shutdown callbacks
    racing one another.  The pinned Jazzy stack then intermittently reports ordinary
    signal exits as deaths and can segfault ``collision_monitor``.  Navigation owns
    consumers of localization state, so stop it first, then localization.
    """
    from nav2_msgs.srv import ManageLifecycleNodes

    deadline = time.monotonic() + timeout_s
    for manager in ("navigation", "localization"):
        client = node.create_client(
            ManageLifecycleNodes, f"/lifecycle_manager_{manager}/manage_nodes"
        )
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not client.wait_for_service(timeout_sec=remaining):
            return False
        request = ManageLifecycleNodes.Request()
        request.command = ManageLifecycleNodes.Request.SHUTDOWN
        future = client.call_async(request)
        while not future.done() and time.monotonic() < deadline:
            time.sleep(0.05)
        if not future.done():
            return False
        try:
            if not future.result().success:
                return False
        except Exception:  # noqa: BLE001
            return False
    # A successful ManageLifecycleNodes response means every managed node reached
    # its final lifecycle state; it does not mean the nodes' RCL destructors have
    # finished settling.  Signalling the launch group immediately (observed at 15 ms)
    # interrupts that work and makes ros2 launch report each cleanly transitioned
    # process as exit -2.  The bounded grace used by the clean six-worker diagnostic
    # lets those callbacks drain before the existing signal-based process cleanup.
    time.sleep(NAV2_SHUTDOWN_SETTLE_S)
    return True


# --------------------------------------------------------------------------
# the episode
# --------------------------------------------------------------------------
def run(req: EpisodeRequest) -> dict:
    import rclpy
    from rclpy.action import ActionClient
    from rclpy.executors import SingleThreadedExecutor
    from geometry_msgs.msg import PoseWithCovarianceStamped
    from nav2_msgs.action import NavigateToPose

    from episode_logger.monitor import EpisodeMonitor
    from episode_logger.writer import SummaryWriter, TOPICS_TO_RECORD
    from experiment_controller import preflight

    prov = provenance()
    if prov["dirty"]:
        raise SystemExit(
            "REFUSING: working tree is dirty. A result that cannot be traced to a "
            "commit is not evidence. Commit, then rerun."
        )

    run_id = str(uuid.uuid4())
    system_cfg = pathlib.Path(req.system)
    if not system_cfg.is_absolute():
        system_cfg = REPO / system_cfg
    system = load_system_config(system_cfg)
    system_id = system["system_id"]

    map_dir = pathlib.Path(req.map_dir)
    if not map_dir.is_absolute():
        map_dir = REPO / map_dir
    route = load_route(map_dir, req.route_id)
    map_spec = route["_map"]
    timeout_s = float(map_spec.get("episode_timeout_s") or 180.0)
    goal_tol = float(map_spec.get("goal_tolerance_m", 0.25))

    out_dir = pathlib.Path(req.out_dir)
    if not out_dir.is_absolute():
        out_dir = REPO / out_dir
    log_dir = REPO / "results" / "logs" / run_id
    bag_dir, bag_archive_dir = _bag_paths(run_id)
    bag_retained_dir = _bag_retained_path(run_id, bag_dir)

    stack = Stack(log_dir)
    terminal = "invalid"
    invalid_reason = "logging_failure"
    duration = 0.0
    measurements = None
    measurement_snapshot_complete = False
    teardown_diagnostics = dict(stack.teardown_diagnostics)
    planning_failures = 0
    goal_distance_gt = None
    nav2_started = False
    shifted_world, shift_params = prepare_shifted_world(
        REPO, map_spec["map_id"], route, req.shift_family, req.severity, req.seed,
        log_dir / "shifted_world.sdf", physics=load_physics_config(),
    )
    if req.expected_shift_params_json:
        declared = {key: value for key, value in shift_params.items() if key not in {
            "rgb_tint", "glare_poses_xy", "palette_rgb", "object_poses_xy",
            "obstacle_poses_xy", "obstacle_width_m", "actor_origins_xy", "world_sha256",
            "object_size_xyz_m", "lidar_scan_height_m", "lidar_invisible_by_geometry",
        }}
        if canonical_params(declared) != req.expected_shift_params_json:
            raise SystemExit("REFUSING: realised shift inputs differ from the immutable manifest")

    try:
        # An episode must start from a clean machine. A surviving node from a previous
        # episode does not merely waste memory: a stale lifecycle node makes the new
        # bringup fail, and the failure looks like a navigation result.
        sweep_orphans()
        for _ in range(20):
            if orphan_count() == 0:
                break
            time.sleep(0.5)
        if orphan_count() != 0:
            invalid_reason = "external_interruption"
            raise EpisodeInvalid(
                f"{orphan_count()} simulator or navigation processes survived the "
                "pre-episode sweep; refusing to start on a dirty machine"
            )

        # rclpy is initialised ONCE, here, and torn down once in the finally block.
        #
        # Preflight used to bring the context up and down on its own before the monitor
        # was created. Re-initialising after a shutdown leaves the default context in a
        # state where new subscriptions are created without error and never deliver a
        # message, which presented as "AMCL did not converge" while AMCL was in fact
        # converged to within 2 cm. One context for the whole episode.
        rclpy.init()

        # --- 1. simulator, at the route's start pose -------------------
        stack.launch(
            "sim", simulation_launch_command(
                map_spec["map_id"], route["start"], shifted_world
            )
        )

        # --- 2. mandatory sensors before anything else -----------------
        spec = dict(preflight.MANDATORY)
        spec.update(preflight.EVALUATION_ONLY)
        if system.get("perception", {}).get("enabled"):
            spec.update(preflight.PERCEPTION)
        pf = preflight.wait_until_ready(spec, timeout_s=PREFLIGHT_TIMEOUT_S)
        if not pf.ok:
            invalid_reason = "missing_mandatory_topic_before_goal"
            raise EpisodeInvalid("preflight failed:\n" + pf.summary())

        # --- 3. navigation stack ---------------------------------------
        #
        # AMCL is seeded through its own parameters rather than by publishing
        # /initialpose after bringup, because publishing afterwards deadlocks:
        #
        #   global_costmap blocks on activation waiting for map -> base_link
        #     -> that transform needs AMCL to publish map -> odom
        #        -> AMCL publishes nothing until it has an initial pose
        #           -> the initial pose was sent only after the action server appeared
        #              -> the action server never appears, because bringup aborted
        #
        # The lifecycle manager gave up after 60 s with "Failed to change state for
        # node: planner_server", which reads like a planner fault and is not one.
        params_path = write_episode_params(
            REPO / "configs" / "nav2" / "nav2_common.yaml",
            log_dir / "nav2_params.yaml",
            float(route["start"]["x"]), float(route["start"]["y"]),
            float(route["start"].get("yaw", 0.0)), system,
        )
        nav2_command = [
            "ros2", "launch", "simulation_worlds", "nav2.launch.py",
            f"map:={map_dir / 'map.yaml'}",
            f"params_file:={params_path}",
        ]
        stack.launch("nav2", nav2_command)
        nav2_started = True

        perception_enabled = bool(system.get("perception", {}).get("enabled"))
        perception_input_topic = (
            "/camera/shifted_image" if perception_enabled and req.shift_family == "camera"
            else "/camera/image"
        )
        monitor = EpisodeMonitor(
            perception_enabled=perception_enabled,
            perception_input_topic=perception_input_topic,
            raw_temperature=(
                float(system["calibration"]["temperature"])
                if system_id == "S2" else None
            ),
        )
        executor = make_monitor_executor()
        (log_dir / "controller.log").open("a").write(
            f"monitor executor: {type(executor).__name__}\n")
        executor.add_node(monitor)
        spin = threading.Thread(target=executor.spin, daemon=True)
        spin.start()

        nav_client = ActionClient(monitor, NavigateToPose, "navigate_to_pose")

        # Nav2 starts with /clock deliberately detached.  The pinned Jazzy rcl action
        # server registers ROS timer jump callbacks before timer initialisation is
        # complete, so a clock sample during lifecycle configuration can dereference a
        # null timer implementation.  Require every lifecycle node to finish first,
        # then enable simulated time everywhere before localisation or measurement.
        # One complete relaunch is permitted before the goal exists: a transient DDS
        # service failure during configuration is host noise, not evidence.
        bringup_failure = None
        for bringup_attempt in (1, 2):
            bringup_failure = nav2_bringup_ready(
                nav_client, monitor, NAV2_READY_TIMEOUT_S)
            if bringup_failure is None:
                break
            if bringup_attempt == 1:
                message = (f"nav2 bringup attempt 1 failed ({bringup_failure}); "
                           "one bounded relaunch\n")
                print(message, end="", flush=True)
                with (log_dir / "controller.log").open("a") as fh:
                    fh.write(message)
                stack.restart_component(
                    "nav2", nav2_command, NAV2_PROCESS_EXIT_TIMEOUT_S)
        if bringup_failure is not None:
            invalid_reason = "missing_mandatory_topic_before_goal"
            raise EpisodeInvalid(f"{bringup_failure} after one bounded relaunch")

        # --- 4. wait for AMCL to converge ------------------------------
        # /initialpose is still published as a belt-and-braces retry, but the parameter
        # seeding above is what breaks the deadlock.
        pub = monitor.create_publisher(PoseWithCovarianceStamped, "/initialpose", 10)
        # Seed AMCL with the pose the robot was actually SPAWNED at, heading included.
        #
        # This previously hard-coded orientation.w = 1.0 while the spawn yaw came from
        # the route, so the filter was initialised facing the wrong way by up to pi
        # radians. Every scan was then matched against the map from the wrong bearing
        # and the estimate diverged by metres within the first few seconds. The old
        # convergence gate compared position only, so it reported a converged filter and
        # the episode proceeded.
        start_yaw = float(route["start"].get("yaw", 0.0))
        init = PoseWithCovarianceStamped()
        init.header.frame_id = "map"
        init.pose.pose.position.x = float(route["start"]["x"])
        init.pose.pose.position.y = float(route["start"]["y"])
        init.pose.pose.orientation.z = math.sin(start_yaw / 2.0)
        init.pose.pose.orientation.w = math.cos(start_yaw / 2.0)
        init.pose.covariance[0] = 0.25
        init.pose.covariance[7] = 0.25
        init.pose.covariance[35] = 0.068

        deadline = time.time() + AMCL_TIMEOUT_S
        while time.time() < deadline and not monitor.amcl_converged():
            init.header.stamp = monitor.get_clock().now().to_msg()
            pub.publish(init)
            time.sleep(1.0)
        if not monitor.amcl_converged():
            invalid_reason = "missing_mandatory_topic_before_goal"
            raise EpisodeInvalid("AMCL did not converge before the goal")

        time.sleep(SETTLE_S)

        # --- 4b. live perception after map localisation exists --------
        # The global risk grid is published in map coordinates, so the node starts only
        # after AMCL provides map -> camera TF. A second odom-frame grid feeds the local
        # costmap. Semantic labels are ground truth and never enter this process.
        if system.get("perception", {}).get("enabled"):
            rgb_topic = "/camera/image"
            if req.shift_family == "camera":
                camera_args = [
                    "ros2", "run", "semantic_perception", "camera_shift_node",
                    "--ros-args", "-p", "use_sim_time:=true", "-p", f"seed:={req.seed}",
                ]
                for key, value in shift_params.items():
                    if key not in {"family", "severity", "seed"}:
                        camera_args.extend(["-p", f"{key}:={str(value).lower() if isinstance(value, bool) else value}"])
                stack.launch("camera_shift", camera_args)
                rgb_topic = "/camera/shifted_image"
            stack.launch("perception", [
                "ros2", "run", "semantic_perception", "live_risk_node",
                "--ros-args", "-p", "use_sim_time:=true",
                "-p", f"repo_root:={REPO}",
                "-p", f"system_config:={system_cfg}",
                "-p", f"rgb_topic:={rgb_topic}",
            ])
            semantic_pf = preflight.wait_until_ready(
                preflight.SEMANTIC_OUTPUTS, timeout_s=PREFLIGHT_TIMEOUT_S
            )
            if not semantic_pf.ok:
                invalid_reason = "missing_mandatory_topic_before_goal"
                raise EpisodeInvalid("semantic preflight failed:\n" + semantic_pf.summary())

        # --- 5. START LOGGING BEFORE THE GOAL --------------------------
        if req.record_bag:
            bag_dir.parent.mkdir(parents=True, exist_ok=True)
            stack.launch("bag", [
                "ros2", "bag", "record", "-s", "mcap", "-o", str(bag_dir),
                *TOPICS_TO_RECORD,
            ])
            time.sleep(2.0)   # let the recorder subscribe before motion starts

        if monitor.spawned_in_collision():
            invalid_reason = "spawn_in_collision"
            raise EpisodeInvalid("full-body contact detected before goal dispatch")
        monitor.start()
        t0 = time.time()
        sim_t0 = _sim_now_s(monitor)

        # --- 6. dispatch the goal --------------------------------------
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = "map"
        goal.pose.header.stamp = monitor.get_clock().now().to_msg()
        goal.pose.pose.position.x = float(route["goal"]["x"])
        goal.pose.pose.position.y = float(route["goal"]["y"])
        # Approach heading: continue in the direction of travel rather than demanding a
        # fixed final orientation the route never specified.
        gyaw = math.atan2(float(route["goal"]["y"]) - float(route["start"]["y"]),
                          float(route["goal"]["x"]) - float(route["start"]["x"]))
        goal.pose.pose.orientation.z = math.sin(gyaw / 2.0)
        goal.pose.pose.orientation.w = math.cos(gyaw / 2.0)

        send = nav_client.send_goal_async(goal)
        while not send.done() and not episode_deadline_reached(
            _sim_now_s(monitor) - sim_t0, time.time() - t0, timeout_s
        ):
            time.sleep(0.1)
        handle = send.result() if send.done() else None
        if handle is None or not handle.accepted:
            terminal = "planner_failure"
            planning_failures = 1
            raise EpisodeFinished()

        result_future = handle.get_result_async()

        # --- 7. poll for a terminal condition --------------------------
        terminal = "timeout"
        while not episode_deadline_reached(
            _sim_now_s(monitor) - sim_t0, time.time() - t0, timeout_s
        ):
            if monitor.snapshot().collision:
                terminal = "collision"
                handle.cancel_goal_async()
                break
            if result_future.done():
                status = result_future.result().status
                # 4 SUCCEEDED, 5 CANCELED, 6 ABORTED
                if status == 4:
                    terminal = "success"
                elif status == 6:
                    terminal = "planner_failure"
                    planning_failures = 1
                else:
                    terminal = "timeout"
                break
            time.sleep(0.1)
        else:
            handle.cancel_goal_async()

        goal_distance_gt = monitor.distance_to(
            float(route["goal"]["x"]), float(route["goal"]["y"]))
        raise EpisodeFinished()

    except EpisodeFinished:
        pass
    except EpisodeInvalid as exc:
        terminal = "invalid"
        (log_dir / "controller.log").write_text(f"episode invalid: {exc}\n")
        print(f"episode invalid: {exc}", file=sys.stderr)
    finally:
        try:
            duration = _sim_now_s(monitor) - sim_t0  # noqa: F821
            wall_duration = time.time() - t0  # noqa: F821
            if duration > 0 and wall_duration > 0:
                print(f"pacing sim={duration:.3f}s wall={wall_duration:.3f}s "
                      f"rtf={duration / wall_duration:.3f}", flush=True)
        except Exception:  # noqa: BLE001
            try:
                duration = time.time() - t0  # noqa: F821
            except Exception:  # noqa: BLE001
                duration = 0.0
        try:
            if goal_distance_gt is None:
                goal_distance_gt = monitor.distance_to(  # noqa: F821
                    float(route["goal"]["x"]), float(route["goal"]["y"]))
            measurements = monitor.snapshot()  # noqa: F821
            monitor.stop()  # noqa: F821
            measurement_snapshot_complete = True
            with (log_dir / "controller.log").open("a") as fh:
                fh.write("measurement snapshot complete\n")
        except Exception:  # noqa: BLE001
            measurements = None
        try:
            if nav2_started and rclpy.ok() and not shutdown_nav2_lifecycle(
                monitor, NAV2_SHUTDOWN_TIMEOUT_S  # noqa: F821
            ):
                with (log_dir / "controller.log").open("a") as fh:
                    fh.write("Nav2 lifecycle shutdown failed; using signal fallback\n")
        except Exception as exc:  # noqa: BLE001
            with (log_dir / "controller.log").open("a") as fh:
                fh.write(f"Nav2 lifecycle shutdown error: {exc}; using signal fallback\n")
        try:
            executor.shutdown()  # noqa: F821
            monitor.destroy_node()  # noqa: F821
        except Exception:  # noqa: BLE001
            pass
        if rclpy.ok():
            rclpy.shutdown()
        teardown_diagnostics = stack.shutdown()

    # --- 8. one immutable row ------------------------------------------
    m = measurements
    collided = bool(m.collision) if m else False

    perception_metrics = m.perception if m else {}
    measurement_missing = bool(
        terminal != "invalid" and (
            m is None or m.active_scan_count < 1
            or (system_id != "S0" and any(
                perception_metrics.get(name) is None for name in (
                    "miou", "ece", "nll", "brier", "mean_uncertainty",
                    "p95_uncertainty", "inference_latency_ms_median",
                    "inference_latency_ms_p95", "missed_frame_rate",
                )
            ))
            or (system_id != "S0" and (
                int(perception_metrics.get("perception_frame_count") or 0) < 1
                or int(perception_metrics.get("perception_pixel_count") or 0) < 1
            ))
            or (system_id == "S2" and (
                any(perception_metrics.get(name) is None for name in (
                    "raw_ece", "raw_nll", "raw_brier",
                ))
                or not perception_metrics.get("calibration_bins_json")
            ))
        )
    )
    if measurement_missing:
        terminal = "invalid"
        invalid_reason = "logging_failure"

    # Success is decided by ground truth, never by the navigation stack.
    #
    # Nav2 reports SUCCEEDED when its own pose estimate lands inside the goal
    # tolerance. If localisation has diverged, the robot reports arrival from metres
    # away. Recording that as success would let a system be rewarded for being
    # confidently wrong, which is the exact failure mode this study exists to measure.
    claimed = terminal == "success"
    gt_distance = goal_distance_gt if goal_distance_gt is not None else float("inf")
    reached = gt_distance <= goal_tol
    success = claimed and reached and not measurement_missing

    if claimed and not reached:
        terminal = "false_arrival"
    if collided and success:
        success, terminal = False, "collision"

    shortest = float(route.get("shortest_path_m") or 0.0)
    # Round BEFORE computing SPL. The row must be internally consistent: a reader who
    # recomputes SPL from the stored path length has to get the stored SPL back, or the
    # schema check rightly rejects the row as untrustworthy.
    executed = round(float(m.path_length_m) if m else 0.0, 4)
    summary = EpisodeSummary(
        run_id=run_id,
        commit_sha=prov["commit_sha"],
        container_digest=prov["container_digest"],
        timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        system_id=system_id,
        map_id=map_dir.name,
        route_id=req.route_id,
        seed=req.seed,
        shift_family=req.shift_family,
        severity=req.severity,
        shift_params_json=canonical_params(shift_params),
        perception_ckpt=str(system.get("perception", {}).get("checkpoint") or "none"),
        calibration_ckpt=str(system.get("calibration", {}).get("method") or "none"),
        risk_config_hash=_config_hash(system_cfg),
        terminal_state=terminal,
        success=success,
        collision=collided,
        timeout=terminal == "timeout",
        invalid_reason=invalid_reason if terminal == "invalid" else "",
        duration_s=round(duration, 3),
        path_length_m=executed,
        shortest_path_m=shortest,
        spl=compute_spl(success, shortest, executed) if terminal != "invalid" else 0.0,
        minimum_clearance_m=(
            round(m.final_clearance, 4) if m and m.final_clearance is not None else None
        ),
        near_collision_count=m.near_collision_count if m else 0,
        collision_count=m.collision_count if m else 0,
        emergency_stop_count=0,
        planning_failures=planning_failures,
        replans=0,
        recoveries=0,
        recovery_time_s=0.0,
        localisation_error_mean_m=round(m.localisation_error_mean_m, 4) if m else 0.0,
        localisation_error_max_m=round(m.localisation_error_max_m, 4) if m else 0.0,
        goal_distance_gt_m=round(gt_distance, 4) if gt_distance != float('inf') else -1.0,
        host=prov["host"],
        gpu=prov["gpu"],
        ros_distro=prov["ros_distro"],
        gazebo_version=prov["gazebo_version"],
        package_lock_hash=_sha256_file(REPO / "configs" / "nav2" / "UPSTREAM.sha256"),
        manifest_hash=os.environ.get("RCN_MANIFEST_HASH", "adhoc"),
        miou=perception_metrics.get("miou"),
        ece=perception_metrics.get("ece"),
        nll=perception_metrics.get("nll"),
        brier=perception_metrics.get("brier"),
        mean_uncertainty=perception_metrics.get("mean_uncertainty"),
        p95_uncertainty=perception_metrics.get("p95_uncertainty"),
        inference_latency_ms_median=perception_metrics.get(
            "inference_latency_ms_median"
        ),
        inference_latency_ms_p95=perception_metrics.get("inference_latency_ms_p95"),
        missed_frame_rate=perception_metrics.get("missed_frame_rate"),
        raw_ece=perception_metrics.get("raw_ece"),
        raw_nll=perception_metrics.get("raw_nll"),
        raw_brier=perception_metrics.get("raw_brier"),
        perception_frame_count=int(
            perception_metrics.get("perception_frame_count") or 0
        ),
        perception_pixel_count=int(
            perception_metrics.get("perception_pixel_count") or 0
        ),
        calibration_bins_json=str(
            perception_metrics.get("calibration_bins_json") or ""
        ),
        measurement_snapshot_complete=measurement_snapshot_complete,
        teardown_diagnostics_json=json.dumps(
            teardown_diagnostics, sort_keys=True, separators=(",", ":")
        ),
        measurement_version="3.0",
        minimum_lidar_range_m=(
            _preserve_lidar_precision(m.final_lidar_range) if m else None
        ),
        minimum_clearance_censored=(m.minimum_clearance_censored if m else None),
        scan_count=(m.active_scan_count if m else 0),
    )

    path = SummaryWriter(out_dir).write(summary)
    print(f"wrote {path}")

    # Protocol section 12: exclusions live in one append-only file with rule, author and
    # timestamp. An invalid episode that is not declared there is an undeclared
    # exclusion, which is exactly what the validator refuses to accept.
    if terminal == "invalid":
        excl = REPO / "results" / "exclusions.log"
        excl.parent.mkdir(parents=True, exist_ok=True)
        with excl.open("a") as fh:
            fh.write(f"{summary.timestamp} | {run_id} | {invalid_reason} | "
                     f"{os.environ.get('USER', 'unknown')} | "
                     f"{system_id} {map_dir.name} {req.route_id} seed={req.seed}\n")

    # Retention policy: keep every failure bag, discard successful ones unless asked.
    if req.record_bag and success and not req.keep_bag_on_success and bag_dir.exists():
        subprocess.run(["rm", "-rf", str(bag_dir)], check=False)
    elif req.record_bag and bag_dir.exists():
        # Active writes may use fast scratch while failures move to a larger durable
        # archive after the recorder has closed.  The repository symlink is evidence
        # metadata; it is never consumed by navigation or a later episode.
        _archive_failure_bag(bag_dir, bag_retained_dir)
        bag_archive_dir.parent.mkdir(parents=True, exist_ok=True)
        if bag_archive_dir != bag_retained_dir \
                and not bag_archive_dir.exists() and not bag_archive_dir.is_symlink():
            bag_archive_dir.symlink_to(bag_retained_dir, target_is_directory=True)

    return summary.to_dict()


class EpisodeFinished(Exception):
    """Normal termination. Not an error."""


class EpisodeInvalid(Exception):
    """Setup failed before the goal. Protocol section 10 invalid-episode rules."""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--system", required=True)
    ap.add_argument("--map", dest="map_dir", required=True)
    ap.add_argument("--route", required=True)
    ap.add_argument("--shift", default="clean")
    ap.add_argument("--severity", type=int, default=0)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", dest="out_dir", default="results/raw")
    ap.add_argument("--record-bag", action="store_true")
    ap.add_argument("--keep-bag-on-success", action="store_true")
    ap.add_argument("--expected-shift-params-json")
    a = ap.parse_args(argv)

    if (a.shift == "clean") != (a.severity == 0):
        print("clean must have severity 0 and severity 0 must be clean", file=sys.stderr)
        return 2

    summary = run(EpisodeRequest(a.system, a.map_dir, a.route, a.shift, a.severity,
                                 a.seed, a.out_dir, a.record_bag, a.keep_bag_on_success,
                                 a.expected_shift_params_json))
    print(json.dumps({k: summary[k] for k in (
        "run_id", "system_id", "route_id", "terminal_state", "success", "collision",
        "duration_s", "path_length_m", "shortest_path_m", "spl",
        "minimum_clearance_m", "localisation_error_mean_m")}, indent=2))
    return 0 if summary["terminal_state"] != "invalid" else 1


if __name__ == "__main__":
    raise SystemExit(main())
