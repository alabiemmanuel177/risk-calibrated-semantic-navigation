"""Bring up Gazebo Harmonic headless with the study robot and the ros_gz bridge.

Deterministic by construction: the server starts paused-free with a fixed seed, the
robot spawns at an explicit pose, and no GUI is ever launched. Rendering happens
headless because the camera sensor must still produce frames.
"""
import os
import pathlib
import subprocess
import tempfile

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument, ExecuteProcess, OpaqueFunction, SetEnvironmentVariable,
)
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

TB3 = "/opt/ros/jazzy/share/nav2_minimal_tb3_sim"


def _resolve_xacro(path: str, **args) -> str:
    """Expand a xacro file to a real .sdf on disk. gz sim needs a path, not a stream."""
    cmd = ["xacro", path] + [f"{k}:={v}" for k, v in args.items()]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    fd, dst = tempfile.mkstemp(suffix=".sdf", prefix=pathlib.Path(path).stem + "_")
    with os.fdopen(fd, "w") as fh:
        fh.write(out)
    return dst


def launch_setup(context, *_a, **_kw):
    pkg = get_package_share_directory("simulation_worlds")
    rd = get_package_share_directory("robot_description")

    world_name = LaunchConfiguration("world").perform(context)
    world_path = LaunchConfiguration("world_path").perform(context)
    x = LaunchConfiguration("x_pose").perform(context)
    y = LaunchConfiguration("y_pose").perform(context)
    yaw = LaunchConfiguration("yaw").perform(context)

    # Hand-authored worlds are xacro; generated worlds are plain SDF. Both are valid.
    xacro_path = os.path.join(pkg, "worlds", f"{world_name}.sdf.xacro")
    plain_path = os.path.join(pkg, "worlds", f"{world_name}.sdf")
    if world_path:
        if not os.path.isabs(world_path) or not os.path.isfile(world_path):
            raise FileNotFoundError(f"world_path must be an existing absolute file: {world_path!r}")
        world_sdf = world_path
    elif os.path.exists(xacro_path):
        world_sdf = _resolve_xacro(xacro_path, headless="true")
    elif os.path.exists(plain_path):
        world_sdf = plain_path
    else:
        raise FileNotFoundError(
            f"no world named {world_name!r} in {os.path.join(pkg, 'worlds')}"
        )
    robot_sdf = _resolve_xacro(os.path.join(rd, "urdf", "rcn_waffle.sdf.xacro"),
                               namespace="")

    gz = ExecuteProcess(
        cmd=["gz", "sim", "-r", "-s", "--headless-rendering", "-v", "1", world_sdf],
        output="screen",
        # Under six-way rendering load Gazebo can need slightly over the launch
        # default five seconds to finish its clean SIGINT path.  Keep this bounded,
        # but avoid misclassifying that normal drain as a SIGTERM escalation.
        sigterm_timeout="15",
    )

    spawn = Node(
        package="ros_gz_sim", executable="create", output="screen",
        arguments=["-name", "turtlebot3_waffle", "-file", robot_sdf,
                   "-x", x, "-y", y, "-z", "0.01", "-Y", yaw],
    )

    bridge = Node(
        package="ros_gz_bridge", executable="parameter_bridge", output="screen",
        parameters=[{
            "config_file": os.path.join(pkg, "config", "bridge.yaml"),
            "expand_gz_topic_names": True,
            "use_sim_time": True,
        }],
    )

    # Static TF for the sensor frames. The bridge supplies odom -> base_footprint only.
    rsp = Node(
        package="robot_state_publisher", executable="robot_state_publisher",
        output="screen",
        parameters=[{
            "use_sim_time": True,
            "robot_description": pathlib.Path(
                os.path.join(TB3, "urdf", "turtlebot3_waffle.urdf")
            ).read_text(),
        }],
    )

    return [gz, spawn, bridge, rsp]


def generate_launch_description():
    return LaunchDescription([
        SetEnvironmentVariable(
            "GZ_SIM_RESOURCE_PATH",
            f"{TB3}/models:{os.path.dirname(TB3)}:"
            + os.environ.get("GZ_SIM_RESOURCE_PATH", ""),
        ),
        DeclareLaunchArgument("world", default_value="dev_00"),
        DeclareLaunchArgument("world_path", default_value=""),
        DeclareLaunchArgument("x_pose", default_value="-2.0"),
        DeclareLaunchArgument("y_pose", default_value="-0.5"),
        DeclareLaunchArgument("yaw", default_value="0.0"),
        OpaqueFunction(function=launch_setup),
    ])
