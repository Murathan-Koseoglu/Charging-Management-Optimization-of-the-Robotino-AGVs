# Charging Management for Robotino AGVs

[![tests](https://github.com/Murathan-Koseoglu/Charging-Management-Optimization-of-the-Robotino-AGVs/actions/workflows/tests.yml/badge.svg)](https://github.com/Murathan-Koseoglu/Charging-Management-Optimization-of-the-Robotino-AGVs/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.12-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Six Festo Robotino AGVs move material between the production modules of the **IoT Factory at
Hochschule Bielefeld (HSBI)**. Each robot used to have its own fixed charging station and went there
whenever it was idle. This project replaces that rule: the software watches every battery over the
fleet interface and sends a robot to the **nearest free charger that fits its model** when it runs low.

![Dashboard of the fleet simulation](docs/dashboard.png)

## How it works

```mermaid
sequenceDiagram
    participant S as Charging server
    participant F as Robotino Fleet interface
    F->>S: connects via TCP (port 13000)
    loop every 2 seconds
        S->>F: GetFleetState
        F->>S: position, voltage and status of all robots
        Note over S: voltage to battery %, find robots at 20 % or less,<br/>pick nearest free compatible charger, reserve it
        S->>F: PushJob GotoPosition (drive to charger)
        S->>F: PushJob BatteryChargerDocking (dock)
    end
```

- **Battery level.** Robotino 3 and 4 have different voltage ranges, so each model gets its own
  conversion. The lower limit for model 3 was raised after a robot died on its way to the dock in the lab.
- **Charger choice.** A charger must fit the model, must not be reserved, and must have no other robot
  within 20 cm. The emptiest robot chooses first.
- **Release.** A charger becomes available again once its robot is charged. Because a docked battery
  reads too high, a minimum charging time applies as well.

The rule picks the nearest charger for one robot at a time. It is a heuristic, not a global optimum.

## Try it without a factory

```bash
git clone https://github.com/Murathan-Koseoglu/Charging-Management-Optimization-of-the-Robotino-AGVs.git
cd Charging-Management-Optimization-of-the-Robotino-AGVs
python -m pip install -r requirements.txt
```

**Charging server with a simulated fleet.** The fake fleet speaks the same protocol over a real TCP
connection. Start each command in its own terminal:

```bash
python -m robotino_charging.server
python -m robotino_charging.fake_fleet
```

```text
INFO Fleet connected from ('127.0.0.1', 57547)
INFO Robotino 22 (19 %) -> charger 12
INFO Robotino 23 (18 %) -> charger 14
INFO Robotino 24 (19 %) -> charger 18
```

**Simulation dashboard.** Three robots work while the others charge; open <http://127.0.0.1:8080>:

```bash
python -m robotino_charging.dashboard
```

**Tests:** `python -m pytest`

## Code

| Module | Purpose |
| --- | --- |
| [`config.py`](robotino_charging/config.py) | Charger positions, robot models, voltage ranges, thresholds |
| [`fleet.py`](robotino_charging/fleet.py) | Reads fleet messages, estimates battery level, builds commands |
| [`manager.py`](robotino_charging/manager.py) | Charging decisions, free of network code and therefore easy to test |
| [`server.py`](robotino_charging/server.py) | TCP connection to the fleet interface |
| [`fake_fleet.py`](robotino_charging/fake_fleet.py) | Stand-in for the lab's fleet interface |
| [`simulation.py`](robotino_charging/simulation.py), [`dashboard.py`](robotino_charging/dashboard.py) | Fleet simulation and its Dash dashboard |

## From lab prototype to this version

The project went from a pure simulation, through manually triggered drive and dock commands, to the
automated charging program tested with the factory's robots. That
[original lab code](https://github.com/Murathan-Koseoglu/Charging-Management-Optimization-of-the-Robotino-AGVs/tree/02d27a1f173e7e0a3ba0de92d98e268353607aff/src)
is kept in the Git history. The current version was cleaned up afterwards and fixes its known problems:

| Lab prototype | Now |
| --- | --- |
| Two robots could be sent to the same charger | Chargers are reserved on assignment |
| A robot counted as charged as soon as it was above 20 % | Released at 90 % after a minimum charging time |
| Battery level could exceed 100 % while charging | Limited to 0–100 % |
| One malformed entry discarded the rest of the message | Only that entry is skipped |

**The cleaned-up version has been tested against the fake fleet, not on the physical robots.** The 90 %
level and the 10-minute minimum are starting values that still need tuning in the factory.

## Context

Academic project for the course *Basics of Programming* in Industrial Engineering at Hochschule Bielefeld (HSBI),
winter semester 2024–2025, completed by a group of four in the IoT Factory.
Released under the [MIT License](LICENSE).
