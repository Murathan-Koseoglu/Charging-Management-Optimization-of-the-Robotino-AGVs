"""Messages exchanged with the Robotino Fleet interface."""
import logging
from dataclasses import dataclass

from .config import ROBOTS, VOLTAGE_RANGE

log = logging.getLogger(__name__)

GET_FLEET_STATE = "GetFleetState\n"


@dataclass(frozen=True)
class RobotState:
    robot_id: int
    x: float
    y: float
    battery_percent: int
    charging: bool = False


def battery_percent(voltage: float, model: int) -> int:
    """Linear estimate between the model's empty and full voltage, limited to 0-100."""
    empty, full = VOLTAGE_RANGE[model]
    return max(0, min(100, int((voltage - empty) / (full - empty) * 100)))


def parse_fleet_state(message: str) -> dict[int, RobotState]:
    """Parse ``FleetState robotinoid:20 x:1.0 y:2.0 batteryvoltage:23.1 ... , robotinoid:21 ...``.

    Robots with missing fields or an unknown ID are skipped, so that one bad entry does
    not hide the rest of the fleet.
    """
    if not message.startswith("FleetState"):
        return {}
    fleet = {}
    for entry in message.removeprefix("FleetState").split(","):
        fields = dict(part.split(":", 1) for part in entry.split() if ":" in part)
        try:
            robot_id = int(fields["robotinoid"])
            fleet[robot_id] = RobotState(
                robot_id=robot_id,
                x=float(fields["x"]),
                y=float(fields["y"]),
                battery_percent=battery_percent(float(fields["batteryvoltage"]), ROBOTS[robot_id]),
                charging=fields.get("charging", "0") == "1",
            )
        except (KeyError, ValueError) as error:
            log.warning("Skipping fleet entry %r: %r", entry.strip(), error)
    return fleet


def goto_charger(job_id: int, robot_id: int, charger_id: int) -> str:
    return f"PushJob GotoPosition {job_id} 1 {robot_id} {charger_id}\n"


def dock(job_id: int, robot_id: int) -> str:
    return f"PushJob BatteryChargerDocking {job_id} 0 {robot_id} DOCK\n"
