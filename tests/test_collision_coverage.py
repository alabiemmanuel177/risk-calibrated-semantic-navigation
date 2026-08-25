from __future__ import annotations

import pathlib
import sys
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rcn.collisions import (  # noqa: E402
    ContactEventCounter, RAW_CONTACT_TOPICS, disqualifying_pairs,
    is_disqualifying_contact,
)


def test_every_robot_collision_geometry_has_a_contact_sensor_and_bridge():
    root = ET.parse(
        ROOT / "src/robot_description/urdf/rcn_waffle.sdf.xacro"
    ).getroot()
    expected_topics = set()
    uncovered = []
    for link in root.findall(".//model[@name='turtlebot3_waffle']/link"):
        collisions = {item.attrib["name"] for item in link.findall("collision")}
        observed = {item.findtext("contact/collision") for item in link.findall("sensor")
                    if item.attrib.get("type") == "contact"}
        uncovered.extend(f"{link.attrib['name']}/{name}" for name in collisions - observed)
        for sensor in link.findall("sensor"):
            if sensor.attrib.get("type") == "contact":
                expected_topics.add(
                    "/world/default/model/turtlebot3_waffle/link/"
                    f"{link.attrib['name']}/sensor/{sensor.attrib['name']}/contact"
                )
    assert not uncovered
    assert len(expected_topics) == 7

    bridge = yaml.safe_load(
        (ROOT / "src/simulation_worlds/config/bridge.yaml").read_text()
    )
    contact_entries = [item for item in bridge if item.get("gz_topic_name") in expected_topics]
    assert {item["gz_topic_name"] for item in contact_entries} == expected_topics
    assert {"/" + item["ros_topic_name"].lstrip("/") for item in contact_entries} \
        == set(RAW_CONTACT_TOPICS)
    assert all(item["direction"] == "GZ_TO_ROS" for item in contact_entries)


def test_contact_filter_excludes_only_support_ground_and_robot_self_contact():
    ground = "ground_plane::link::collision"
    wall = "wall_003::link::collision"
    wheel = "turtlebot3_waffle::wheel_left_link::wheel_left_collision"
    caster = "turtlebot3_waffle::caster_back_right_link::collision"
    camera = "turtlebot3_waffle::camera_link::collision"
    base = "turtlebot3_waffle::base_link::base_collision"
    assert not is_disqualifying_contact(wheel, ground)
    assert not is_disqualifying_contact(ground, caster)
    assert not is_disqualifying_contact(base, camera)
    assert is_disqualifying_contact(camera, wall)
    assert is_disqualifying_contact(wall, wheel)
    assert is_disqualifying_contact(base, ground)

    def contact(first, second):
        return SimpleNamespace(
            collision1=SimpleNamespace(name=first),
            collision2=SimpleNamespace(name=second),
        )

    assert disqualifying_pairs([
        contact(wheel, ground), contact(camera, wall), contact(base, camera),
    ]) == [(camera, wall)]


def test_sustained_contact_is_one_event_and_rearms_after_silence():
    counter = ContactEventCounter(rearm_s=.25)
    assert counter.observe(1.00)
    assert not counter.observe(1.02)
    assert not counter.observe(1.26)  # only .24 s since the latest contact
    assert counter.count == 1
    assert counter.observe(1.52)
    assert counter.count == 2
