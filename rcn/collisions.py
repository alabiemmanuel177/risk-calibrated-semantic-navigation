"""Frozen full-body contact classification for navigation outcomes."""
from __future__ import annotations

from collections.abc import Iterable

ROBOT_MODEL = "turtlebot3_waffle"
GROUND_MODEL = "ground_plane"
SUPPORT_LINKS = frozenset({
    "wheel_left_link", "wheel_right_link",
    "caster_back_left_link", "caster_back_right_link",
})

# One bridge topic per contact sensor prevents ROS topic remapping ambiguity. The
# episode monitor consumes all seven and republishes only disqualifying contacts on
# /collision_event, so bags are not flooded by normal wheel/caster support contacts.
RAW_CONTACT_TOPICS = (
    "/collision_raw/base_contact",
    "/collision_raw/wheel_left_contact",
    "/collision_raw/wheel_right_contact",
    "/collision_raw/caster_back_right_contact",
    "/collision_raw/caster_back_left_contact",
    "/collision_raw/lidar_contact",
    "/collision_raw/camera_contact",
)


class ContactEventCounter:
    """Count contact bursts, requiring silence before a new event can begin."""

    def __init__(self, rearm_s: float = 0.25) -> None:
        if rearm_s <= 0:
            raise ValueError("contact rearm interval must be positive")
        self.rearm_s = float(rearm_s)
        self.last_contact_s: float | None = None
        self.count = 0

    def observe(self, stamp_s: float) -> bool:
        stamp_s = float(stamp_s)
        new = self.last_contact_s is None or stamp_s - self.last_contact_s > self.rearm_s
        if new:
            self.count += 1
        self.last_contact_s = stamp_s
        return new


def _is_robot(name: str) -> bool:
    return ROBOT_MODEL in str(name)


def _is_expected_support_ground(robot_collision: str, other_collision: str) -> bool:
    return GROUND_MODEL in str(other_collision) and any(
        link in str(robot_collision) for link in SUPPORT_LINKS
    )


def is_disqualifying_contact(collision1: str, collision2: str) -> bool:
    """Classify a simulator collision pair using the frozen whole-robot filter."""
    first, second = str(collision1), str(collision2)
    first_robot, second_robot = _is_robot(first), _is_robot(second)
    if first_robot and second_robot:
        return False
    if not first_robot and not second_robot:
        return False
    robot, other = (first, second) if first_robot else (second, first)
    if _is_expected_support_ground(robot, other):
        return False
    return True


def disqualifying_pairs(contacts: Iterable[object]) -> list[tuple[str, str]]:
    """Return the disqualifying collision-name pairs from a Contacts message body."""
    pairs = [
        (str(contact.collision1.name), str(contact.collision2.name))
        for contact in contacts
    ]
    return [pair for pair in pairs if is_disqualifying_contact(*pair)]
