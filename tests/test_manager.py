from robotino_charging import config
from robotino_charging.fleet import RobotState
from robotino_charging.manager import ChargingManager


def fleet(*robots):
    return {r.robot_id: r for r in robots}


def test_healthy_robots_keep_working():
    assert ChargingManager().update(fleet(RobotState(20, 0, 3, 21)), now=0) == []


def test_low_robot_drives_to_nearest_compatible_charger_and_docks():
    # Chargers 17 and 18 are closer but only fit model 4.
    commands = ChargingManager().update(fleet(RobotState(20, -0.3, 0, 15)), now=0)
    assert commands == ["PushJob GotoPosition 51 1 20 13\n", "PushJob BatteryChargerDocking 52 0 20 DOCK\n"]


def test_two_low_robots_never_share_a_charger():
    manager = ChargingManager()
    manager.update(fleet(RobotState(20, 0, 3, 15), RobotState(21, 0, 3, 10)), now=0)
    chargers = [a.charger_id for a in manager.assignments.values()]
    assert len(set(chargers)) == 2
    assert manager.assignments[21].charger_id == 13  # the emptier robot gets the nearer dock


def test_physically_occupied_charger_is_skipped():
    dock = config.CHARGERS[13]
    manager = ChargingManager()
    manager.update(fleet(RobotState(20, 0, 3, 15), RobotState(22, dock.x, dock.y + 0.1, 80)), now=0)
    assert manager.assignments[20].charger_id == 14


def test_commands_are_sent_once():
    manager = ChargingManager()
    robots = fleet(RobotState(20, 0, 3, 15))
    assert manager.update(robots, now=0)
    assert manager.update(robots, now=2) == []


def test_waits_when_every_compatible_charger_is_taken():
    manager = ChargingManager(robots={20: 4, 24: 4, 25: 4})
    manager.update(fleet(RobotState(24, 0, 3, 5), RobotState(25, 0, 3, 6), RobotState(20, 0, 3, 7)), now=0)
    assert set(manager.assignments) == {24, 25}


def test_charger_is_released_only_when_charged_long_enough():
    manager = ChargingManager()
    manager.update(fleet(RobotState(20, 0, 3, 15)), now=0)
    full = fleet(RobotState(20, -0.162, 1.525, 100, charging=True))
    manager.update(full, now=30)  # high voltage right after docking
    assert 20 in manager.assignments
    manager.update(fleet(RobotState(20, -0.162, 1.525, 60, charging=True)), now=config.MIN_CHARGE_SECONDS + 1)
    assert 20 in manager.assignments
    manager.update(full, now=config.MIN_CHARGE_SECONDS + 1)
    assert 20 not in manager.assignments
