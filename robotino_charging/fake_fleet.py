"""Stand-in for the lab's fleet interface, to run the server without any robots.

    python -m robotino_charging.fake_fleet

Connects to the server, answers GetFleetState and executes PushJob commands: robots drive
to the assigned charger, dock and recharge. Positions and voltages are made up.
"""
import argparse
import math
import random
import socket
import time

from . import config

SPEED = 1.5  # metres per state request
DRAIN = 0.12  # volts per state request
CHARGE = 0.5


class FakeRobot:
    def __init__(self, robot_id, rng):
        self.robot_id = robot_id
        self.empty, self.full = config.VOLTAGE_RANGE[config.ROBOTS[robot_id]]
        self.x, self.y = rng.uniform(-15, 0), rng.uniform(2.5, 5)
        self.voltage = rng.uniform(self.empty + 1.2, self.full)
        self.target = None
        self.docking = False

    @property
    def charging(self):
        return self.docking and self.target is not None and math.dist((self.x, self.y), self.target) < 0.01

    def step(self):
        if self.charging:
            self.voltage = min(self.full, self.voltage + CHARGE)
            return
        self.voltage = max(self.empty, self.voltage - DRAIN)
        if self.target:
            distance = math.dist((self.x, self.y), self.target)
            share = min(1.0, SPEED / distance) if distance else 1.0
            self.x += (self.target[0] - self.x) * share
            self.y += (self.target[1] - self.y) * share

    def __str__(self):
        return (f"robotinoid:{self.robot_id} x:{self.x:.3f} y:{self.y:.3f} phi:0.0 "
                f"batteryvoltage:{self.voltage:.2f} current:0.0 charging:{int(self.charging)} state:IDLE")


class FakeFleet:
    def __init__(self, seed=7):
        rng = random.Random(seed)
        self.robots = {robot_id: FakeRobot(robot_id, rng) for robot_id in config.ROBOTS}

    def answer(self, line: str) -> str | None:
        words = line.split()
        if words == ["GetFleetState"]:
            for robot in self.robots.values():
                robot.step()
            return "FleetState " + " , ".join(map(str, self.robots.values())) + "\n"
        if words[:2] == ["PushJob", "GotoPosition"]:
            charger = config.CHARGERS[int(words[5])]
            self.robots[int(words[4])].target = (charger.x, charger.y)
        elif words[:2] == ["PushJob", "BatteryChargerDocking"]:
            self.robots[int(words[4])].docking = True
        return None

    def run(self, host, port, on_command=print):
        with socket.create_connection((host, port)) as conn, conn.makefile("r", encoding="utf-8") as lines:
            for line in lines:
                if line.startswith("PushJob"):
                    on_command(line.strip())
                reply = self.answer(line)
                if reply:
                    conn.sendall(reply.encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=config.PORT)
    args = parser.parse_args()
    stamp = lambda command: print(time.strftime("%H:%M:%S"), command, flush=True)  # noqa: E731
    try:
        FakeFleet().run(args.host, args.port, stamp)
    except ConnectionRefusedError:
        parser.exit(1, f"No server on {args.host}:{args.port}. Start robotino_charging.server first.\n")
    except OSError:
        print("Server closed the connection.")
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
