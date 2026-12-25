"""Discrete simulation of the fleet: three robots work while the others charge."""
import random
from dataclasses import dataclass

from . import config

ROBOTS_NEEDED = 3
CHARGE_PER_CYCLE = 16  # percent
DRAIN_PER_CYCLE = (10, 12)  # percent, drawn at random


@dataclass
class SimRobot:
    robot_id: int
    model: int
    battery: int = 100
    charger_id: int | None = None
    task: str | None = None

    @property
    def working(self):
        return self.charger_id is None


class FleetSimulation:
    """Advance the fleet cycle by cycle with :meth:`step`."""

    def __init__(self, seed=None, robots=config.ROBOTS, chargers=config.CHARGERS):
        self.rng = random.Random(seed)
        self.chargers = chargers
        self.robots = [SimRobot(robot_id, model) for robot_id, model in robots.items()]
        self.cycle = 0
        self.swaps = 0
        self._next_task = 0
        for robot in self.robots[ROBOTS_NEEDED:]:
            robot.charger_id = self._free_charger(robot)
        for robot in self.robots[:ROBOTS_NEEDED]:
            robot.task = self._new_task()
        self.history = [self._snapshot()]

    def step(self):
        self.cycle += 1
        for robot in self.robots:
            if robot.working:
                robot.battery = max(0, robot.battery - self.rng.randint(*DRAIN_PER_CYCLE))
            else:
                robot.battery = min(100, robot.battery + CHARGE_PER_CYCLE)
        for robot in self.robots:
            if robot.working and robot.battery <= config.LOW_BATTERY_PERCENT:
                self._swap(robot)
        self.history.append(self._snapshot())

    def _swap(self, low):
        """Send a low robot to a charger and let the fullest charging robot take its task."""
        candidates = [r for r in self.robots if not r.working]
        replacement = max(candidates, key=lambda r: r.battery)
        released = replacement.charger_id
        replacement.charger_id = None
        charger = self._free_charger(low)
        if charger is None or replacement.battery <= config.LOW_BATTERY_PERCENT:
            replacement.charger_id = released
            return
        low.charger_id = charger
        replacement.task, low.task = low.task, None
        self.swaps += 1

    def _free_charger(self, robot):
        taken = {r.charger_id for r in self.robots}
        return next((c for c, spec in self.chargers.items() if spec.model == robot.model and c not in taken), None)

    def _new_task(self):
        self._next_task += 1
        return f"Task {self._next_task}"

    def _snapshot(self):
        return {robot.robot_id: robot.battery for robot in self.robots}
