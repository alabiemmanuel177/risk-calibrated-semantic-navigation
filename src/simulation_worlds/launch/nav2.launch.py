"""Bring up Nav2 with AMCL on a known map.

AMCL on a prebuilt map rather than live SLAM is a deliberate scope decision, per the
protocol: it keeps localisation error in the episode without letting SLAM instability
become the dominant failure mode in a study about perception uncertainty.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

NAV2 = get_package_share_directory("nav2_bringup")


def generate_launch_description():
    params = LaunchConfiguration("params_file")
    map_yaml = LaunchConfiguration("map")

    return LaunchDescription([
        DeclareLaunchArgument("map", description="full path to the map yaml"),
        DeclareLaunchArgument(
            "params_file",
            default_value=os.path.join(
                os.path.dirname(get_package_share_directory("simulation_worlds")),
                "..", "..", "..", "configs", "nav2", "nav2_common.yaml",
            ),
        ),
        DeclareLaunchArgument("autostart", default_value="true"),

        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(NAV2, "launch", "localization_launch.py")),
            launch_arguments={
                "map": map_yaml,
                "params_file": params,
                # Keep /clock detached while Nav2 configures its rcl action servers.
                # Jazzy's rcl_action_server_init creates ROS timers through the C API:
                # it registers each timer's jump callback before timer->impl exists and
                # therefore bypasses rclcpp's clock mutex.  A concurrent /clock sample
                # can dereference that null implementation.  The episode controller
                # enables simulated time on every Nav2 node after all lifecycle nodes
                # are ACTIVE and before localisation, logging or goal dispatch.
                "use_sim_time": "false",
                "autostart": LaunchConfiguration("autostart"),
            }.items(),
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                os.path.join(NAV2, "launch", "navigation_launch.py")),
            launch_arguments={
                "params_file": params,
                "use_sim_time": "false",
                "autostart": LaunchConfiguration("autostart"),
            }.items(),
        ),
    ])
