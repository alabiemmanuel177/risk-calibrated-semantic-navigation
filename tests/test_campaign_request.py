"""Regression checks for immutable-manifest request construction."""
import pathlib
import signal
import subprocess
import sys
import threading
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "experiment_controller"))

from experiment_controller.run_campaign import (  # noqa: E402
    MAX_WORKERS,
    episode_command,
    request_from_row,
    run_parallel,
    worker_environment,
)
from experiment_controller.run_episode import (  # noqa: E402
    _archive_failure_bag, _bag_paths, _bag_retained_path, _gpu,
    _parse_rocm_product_csv, _preserve_lidar_precision,
    NAV2_LIFECYCLE_NODES, NAV2_PARAMETER_NODES, NAV2_SHUTDOWN_SETTLE_S,
    Stack, enable_nav2_sim_time, shutdown_sim_bridges,
    shutdown_nav2_lifecycle, source_tree_dirty, wait_for_lifecycle_active,
    wait_for_nav2_active,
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
    environments = [worker_environment(index, 60, "pilot") for index in range(12)]
    assert {env["ROS_DOMAIN_ID"] for env in environments} == {
        "60", "61", "62", "63", "64", "65", "66", "67", "68", "69", "70", "71",
    }
    assert len({env["GZ_PARTITION"] for env in environments}) == MAX_WORKERS
    assert len({env["RCN_WORKER_ID"] for env in environments}) == MAX_WORKERS
    assert len({env["ROS_LOG_DIR"] for env in environments}) == MAX_WORKERS
    assert len({env["GZ_HOMEDIR"] for env in environments}) == MAX_WORKERS


def test_worker_environment_overrides_polluted_middleware(monkeypatch):
    monkeypatch.setenv("RMW_IMPLEMENTATION", "rmw_fastrtps_cpp")
    monkeypatch.setenv("CYCLONEDDS_URI", "file:///tmp/wrong.xml")
    monkeypatch.setenv("ROS_AUTOMATIC_DISCOVERY_RANGE", "SUBNET")
    monkeypatch.setenv("GZ_IP", "192.0.2.1")

    environment = worker_environment(2, 60, "pilot")

    assert environment["RMW_IMPLEMENTATION"] == "rmw_cyclonedds_cpp"
    assert environment["CYCLONEDDS_URI"] == (
        f"file://{ROOT / 'configs' / 'dds' / 'cyclonedds.xml'}"
    )
    assert environment["ROS_AUTOMATIC_DISCOVERY_RANGE"] == "LOCALHOST"
    assert environment["GZ_IP"] == "127.0.0.1"


def test_lifecycle_gate_waits_past_discovery_until_active():
    from lifecycle_msgs.msg import State

    class Future:
        def __init__(self, state_id):
            self.response = SimpleNamespace(
                current_state=SimpleNamespace(id=state_id),
            )

        def done(self):
            return True

        def result(self):
            return self.response

    class Client:
        states = iter((State.PRIMARY_STATE_INACTIVE, State.PRIMARY_STATE_ACTIVE))

        def wait_for_service(self, timeout_sec):
            return timeout_sec > 0

        def call_async(self, _request):
            return Future(next(self.states))

    node = SimpleNamespace(create_client=lambda _kind, _name: Client())
    assert wait_for_lifecycle_active(node, "/bt_navigator/get_state", 1.0)


def test_complete_nav2_lifecycle_set_precedes_sim_time(monkeypatch):
    seen = []

    def active(_node, service_name, _timeout_s):
        seen.append(service_name)
        return True

    monkeypatch.setattr(
        "experiment_controller.run_episode.wait_for_lifecycle_active", active
    )
    assert wait_for_nav2_active(object(), 1.0)
    assert seen == [f"/{name}/get_state" for name in NAV2_LIFECYCLE_NODES]


def test_sim_time_activation_covers_every_nav2_process(monkeypatch):
    seen = []

    class Future:
        def done(self):
            return True

        def result(self):
            return SimpleNamespace(results=[SimpleNamespace(successful=True)])

    class Client:
        def __init__(self, _node, remote_node_name):
            self.remote_node_name = remote_node_name

        def wait_for_services(self, timeout_sec):
            return timeout_sec > 0

        def set_parameters(self, parameters):
            seen.append((self.remote_node_name, parameters[0].value))
            return Future()

    monkeypatch.setattr("rclpy.parameter_client.AsyncParameterClient", Client)
    assert enable_nav2_sim_time(object(), 1.0)
    assert seen == [(name, True) for name in NAV2_PARAMETER_NODES]


def test_nav2_shutdown_orders_navigation_before_localization_and_settles(monkeypatch):
    from nav2_msgs.srv import ManageLifecycleNodes

    seen = []
    sleeps = []
    monkeypatch.setattr(
        "experiment_controller.run_episode.time.sleep", sleeps.append,
    )

    class Future:
        def done(self):
            return True

        def result(self):
            return SimpleNamespace(success=True)

    class Client:
        def __init__(self, service_name):
            self.service_name = service_name

        def wait_for_service(self, timeout_sec):
            return timeout_sec > 0

        def call_async(self, request):
            assert request.command == ManageLifecycleNodes.Request.SHUTDOWN
            seen.append(self.service_name)
            return Future()

    node = SimpleNamespace(
        create_client=lambda _kind, service_name: Client(service_name)
    )

    assert shutdown_nav2_lifecycle(node, 1.0)
    assert seen == [
        "/lifecycle_manager_navigation/manage_nodes",
        "/lifecycle_manager_localization/manage_nodes",
    ]
    assert sleeps == [NAV2_SHUTDOWN_SETTLE_S]


def test_stack_waits_for_nav2_exit_before_signalling_simulator(tmp_path, monkeypatch):
    events = []

    class Proc:
        def __init__(self, name, pid):
            self.name = name
            self.pid = pid
            self.polls = 0

        def poll(self):
            self.polls += 1
            events.append(f"poll_{self.name}")
            if self.name == "nav2" and self.polls >= 2:
                events.append("nav2_exited")
                return 0
            return None if self.polls == 1 else 0

    sim = Proc("sim", 10)
    nav2 = Proc("nav2", 20)
    perception = Proc("perception", 30)
    stack = Stack(tmp_path)
    stack.procs = [("sim", sim), ("nav2", nav2), ("perception", perception)]

    monkeypatch.setattr(
        "experiment_controller.run_episode.os.getpgid", lambda pid: pid,
    )
    monkeypatch.setattr(
        "experiment_controller.run_episode.os.killpg",
        lambda pid, _signal: events.append(f"group_signal_{pid}"),
    )
    monkeypatch.setattr(
        "experiment_controller.run_episode.os.kill",
        lambda pid, _signal: events.append(f"signal_{pid}"),
    )
    monkeypatch.setattr(
        "experiment_controller.run_episode.sweep_orphans", lambda: None,
    )
    monkeypatch.setattr(
        "experiment_controller.run_episode.time.sleep", lambda _seconds: None,
    )
    monkeypatch.setattr(
        "experiment_controller.run_episode.shutdown_sim_bridges",
        lambda pid, _timeout: (events.append(f"bridge_shutdown_{pid}") or (1, 1)),
    )

    stack.shutdown()

    assert events.index("nav2_exited") < events.index("signal_10")
    assert events.index("bridge_shutdown_10") < events.index("signal_10")
    assert not any(event.startswith("group_signal_") for event in events)


def test_sim_bridge_shutdown_signals_bridge_before_parent_cleanup(monkeypatch):
    signals = []
    monkeypatch.setattr(
        "experiment_controller.run_episode._descendant_pids_matching",
        lambda parent, token: [41] if (parent, token) == (10, "parameter_bridge") else [],
    )
    monkeypatch.setattr(
        "experiment_controller.run_episode.os.kill",
        lambda pid, sig: signals.append((pid, sig)),
    )
    monkeypatch.setattr(pathlib.Path, "exists", lambda _path: False)

    assert shutdown_sim_bridges(10, 1.0) == (1, 1)
    assert signals == [(41, signal.SIGINT)]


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


def test_manifest_can_predeclare_success_bag_retention():
    row = {
        "system_id": "S2", "map_id": "test_00", "route_id": "test_00_r0",
        "shift_family": "clean", "severity": "0", "seed": "0",
        "shift_params_json": "{}", "retain_success_bag": "true",
    }
    request = request_from_row(row, ROOT / "results" / "raw")
    assert request.keep_bag_on_success is True
    assert "--keep-bag-on-success" in episode_command(row, ROOT / "results" / "raw")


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
    assert run_parallel(rows, tmp_path, workers=3, domain_base=60, campaign="pilot") == 0
    assert len(seen) == 9
    assert len(set(seen)) == 9


def test_parallel_queue_stops_claiming_after_first_invalid_row(tmp_path, monkeypatch):
    seen = []

    def fake_run(command, **_kwargs):
        seen.append(command[command.index("--seed") + 1])
        return subprocess.CompletedProcess(
            command, 1, "wrote invalid.csv\n", "episode invalid: preflight failed\n",
        )

    monkeypatch.setattr("experiment_controller.run_campaign.subprocess.run", fake_run)
    monkeypatch.setenv("RCN_MANIFEST_HASH", "manifest")
    rows = [{
        "system_id": "S3", "map_id": "val_00", "route_id": "val_00_r0",
        "shift_family": "clean", "severity": "0", "seed": str(i),
        "shift_params_json": "{}",
    } for i in range(4)]
    assert run_parallel(rows, tmp_path, workers=1, domain_base=60, campaign="pilot") == 1
    assert seen == ["0"]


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


def test_amd_gpu_provenance_uses_pci_without_opening_render_node(monkeypatch):
    calls = []

    def fake_run(command, **_kwargs):
        calls.append(command)
        if command[0] == "nvidia-smi":
            return SimpleNamespace(stdout="")
        return SimpleNamespace(stdout=(
            "0000:07:00.0 VGA compatible controller [0300]: Advanced Micro Devices, "
            "Inc. [AMD/ATI] Device [1002:7551]\n"
        ))

    monkeypatch.setattr("experiment_controller.run_episode.subprocess.run", fake_run)
    assert "AMD/ATI" in _gpu()
    assert ["lspci", "-D", "-nn"] in calls
    assert not any(command[0] == "rocm-smi" for command in calls)


def test_submillimetre_lidar_range_is_not_rounded_to_zero():
    measured = 0.000049
    assert round(measured, 4) == 0.0
    assert _preserve_lidar_precision(measured) == measured
    assert _preserve_lidar_precision(measured) > 0.0


def test_external_bag_root_preserves_repository_archive_path(monkeypatch):
    monkeypatch.setenv("RCN_BAG_ROOT", "/mnt/ssd/rcn-test-bags")
    active, archive = _bag_paths("run-123")
    assert active == pathlib.Path("/mnt/ssd/rcn-test-bags/run-123")
    assert archive == ROOT / "results" / "bags" / "run-123"


def test_failure_bag_can_move_from_active_scratch_to_durable_archive(tmp_path):
    active = tmp_path / "scratch" / "run-123"
    retained = tmp_path / "archive" / "run-123"
    active.mkdir(parents=True)
    (active / "data.mcap").write_bytes(b"immutable bag")

    _archive_failure_bag(active, retained)

    assert not active.exists()
    assert (retained / "data.mcap").read_bytes() == b"immutable bag"


def test_external_failure_archive_is_separate_from_active_scratch(monkeypatch):
    monkeypatch.setenv("RCN_BAG_ROOT", "/nvme/rcn-scratch")
    monkeypatch.setenv("RCN_BAG_ARCHIVE_ROOT", "/mnt/ssd/rcn-archive")
    active, _link = _bag_paths("run-123")
    assert _bag_retained_path("run-123", active) == pathlib.Path(
        "/mnt/ssd/rcn-archive/run-123"
    )


def test_external_bag_root_rejects_relative_or_root_path(monkeypatch):
    for value in ("relative", "/"):
        monkeypatch.setenv("RCN_BAG_ROOT", value)
        try:
            _bag_paths("run-123")
        except ValueError:
            pass
        else:
            raise AssertionError(f"unsafe bag root accepted: {value}")
