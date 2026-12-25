"""Charging decisions: who charges, where, and when a robot goes back to work."""
import itertools
import logging
import math
from dataclasses import dataclass

from . import config, fleet
from .fleet import RobotState

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Assignment:
    charger_id: int
    since: float


class ChargingManager:
    """Assigns low-battery robots to the nearest free charger of their model.

    A charger stays reserved from the moment it is assigned until its robot is charged,
    so two robots are never sent to the same dock.
    """

    def __init__(self, chargers=config.CHARGERS, robots=config.ROBOTS, first_job_id=51):
        self.chargers = chargers
        self.robots = robots
        self.assignments: dict[int, Assignment] = {}
        self._job_ids = itertools.count(first_job_id)

    def update(self, robots: dict[int, RobotState], now: float) -> list[str]:
        """Process one fleet state and return the commands to send, in order."""
        self._release_charged(robots, now)
        waiting = [
            r for r in robots.values()
            if r.battery_percent <= config.LOW_BATTERY_PERCENT
            and r.robot_id not in self.assignments
            and not r.charging
        ]
        commands = []
        for robot in sorted(waiting, key=lambda r: r.battery_percent):
            charger_id = self.nearest_free_charger(robot, robots)
            if charger_id is None:
                log.warning("Robotino %s needs charging, but no charger is free", robot.robot_id)
                continue
            self.assignments[robot.robot_id] = Assignment(charger_id, now)
            log.info("Robotino %s (%s %%) -> charger %s", robot.robot_id, robot.battery_percent, charger_id)
            commands += [
                fleet.goto_charger(next(self._job_ids), robot.robot_id, charger_id),
                fleet.dock(next(self._job_ids), robot.robot_id),
            ]
        return commands

    def nearest_free_charger(self, robot: RobotState, robots: dict[int, RobotState]) -> int | None:
        reserved = {a.charger_id for a in self.assignments.values()}
        others = [r for r in robots.values() if r.robot_id != robot.robot_id]
        free = {
            charger_id: math.dist((robot.x, robot.y), (c.x, c.y))
            for charger_id, c in self.chargers.items()
            if c.model == self.robots[robot.robot_id]
            and charger_id not in reserved
            and all(math.dist((r.x, r.y), (c.x, c.y)) > config.CHARGER_OCCUPIED_RADIUS for r in others)
        }
        return min(free, key=free.get, default=None)

    def _release_charged(self, robots, now):
        for robot_id, assignment in list(self.assignments.items()):
            robot = robots.get(robot_id)
            if (robot and robot.battery_percent >= config.CHARGED_PERCENT
                    and now - assignment.since >= config.MIN_CHARGE_SECONDS):
                log.info("Robotino %s is charged, charger %s is free again", robot_id, assignment.charger_id)
                del self.assignments[robot_id]
