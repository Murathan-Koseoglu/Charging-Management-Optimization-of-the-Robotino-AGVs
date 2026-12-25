import pytest

from robotino_charging.fleet import RobotState, battery_percent, dock, goto_charger, parse_fleet_state

MESSAGE = ("FleetState robotinoid:20 x:-1.5 y:2.25 phi:0.1 batteryvoltage:22.0 current:1.2 charging:0 state:IDLE "
           "ipaddress:10.0.0.1 , robotinoid:24 x:0.0 y:0.0 phi:0.0 batteryvoltage:15.8 current:0.0 charging:1 state:IDLE")


@pytest.mark.parametrize("voltage, model, percent", [
    (24.5, 3, 100), (19.5, 3, 0), (22.0, 3, 50), (20.6, 4, 100), (18.2, 4, 50),
    (27.0, 3, 100),  # voltage rises above the nominal maximum while docked
    (12.0, 4, 0),
])
def test_battery_percent(voltage, model, percent):
    assert battery_percent(voltage, model) == pytest.approx(percent, abs=1)


def test_parse_fleet_state():
    assert parse_fleet_state(MESSAGE) == {
        20: RobotState(20, -1.5, 2.25, 50, charging=False),
        24: RobotState(24, 0.0, 0.0, 0, charging=True),
    }


@pytest.mark.parametrize("bad_entry", ["robotinoid:21 x:abc y:0 batteryvoltage:22", "robotinoid:99 x:0 y:0 batteryvoltage:22",
                                       "x:0 y:0 batteryvoltage:22", ""])
def test_bad_entries_do_not_hide_the_rest_of_the_fleet(bad_entry):
    assert set(parse_fleet_state(f"{MESSAGE} , {bad_entry}")) == {20, 24}


def test_other_messages_are_ignored():
    assert parse_fleet_state("JobAccepted 51") == {}


def test_command_format():
    assert goto_charger(51, 20, 13) == "PushJob GotoPosition 51 1 20 13\n"
    assert dock(52, 20) == "PushJob BatteryChargerDocking 52 0 20 DOCK\n"
