"""Fleet layout and charging parameters of the IoT Factory."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Charger:
    x: float  # metres, factory coordinates
    y: float
    model: int  # Robotino generation the dock fits


CHARGERS = {
    11: Charger(-15.262, 0.853, 3),
    12: Charger(-14.215, 0.830, 3),
    13: Charger(-0.162, 1.525, 3),
    14: Charger(-8.677, -0.988, 3),
    17: Charger(-0.504, -0.949, 4),
    18: Charger(-0.276, 0.067, 4),
}

# Robot ID -> Robotino generation
ROBOTS = {20: 3, 21: 3, 22: 3, 23: 3, 24: 4, 25: 4}

# Battery voltage at 0 % and 100 %. The lower limit for model 3 was raised from 18.5 V
# after a robot died on its way to the charger during lab testing.
VOLTAGE_RANGE = {3: (19.5, 24.5), 4: (15.8, 20.6)}

LOW_BATTERY_PERCENT = 20
CHARGED_PERCENT = 90
# A docked battery reads a higher voltage than it can hold, so the percentage alone
# would release a robot right after docking.
MIN_CHARGE_SECONDS = 600

CHARGER_OCCUPIED_RADIUS = 0.2  # metres
POLL_SECONDS = 2.0
PORT = 13000
