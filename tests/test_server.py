"""The real server talks to the fake fleet over a local socket."""
import socket
import threading

from robotino_charging import config
from robotino_charging.fake_fleet import FakeFleet
from robotino_charging.manager import ChargingManager
from robotino_charging.server import handle


def test_low_robots_end_up_charging_at_their_own_compatible_dock():
    fake, manager = FakeFleet(), ChargingManager()
    commands, done = [], threading.Event()

    class Enough(Exception):
        pass

    def clock(ticks=iter(range(400))):
        try:
            return float(next(ticks))
        except StopIteration:
            raise Enough from None

    with socket.create_server(("127.0.0.1", 0)) as server:
        def client():
            try:
                fake.run(*server.getsockname(), on_command=commands.append)
            except OSError:
                pass  # the server side closed first
            done.set()

        threading.Thread(target=client, daemon=True).start()
        conn, _ = server.accept()
        with conn:
            try:
                handle(conn, manager, poll_seconds=1, clock=clock)
            except Enough:
                pass
    assert done.wait(5)

    assert commands, "no robot was sent to charge"
    docks = {robot_id: a.charger_id for robot_id, a in manager.assignments.items()}
    assert len(set(docks.values())) == len(docks)
    assert all(config.CHARGERS[c].model == config.ROBOTS[r] for r, c in docks.items())
    assert any(robot.charging for robot in fake.robots.values())


def test_message_split_across_packets_and_without_line_end():
    ours, theirs = socket.socketpair()
    manager = ChargingManager()
    worker = threading.Thread(target=handle, args=(ours, manager), kwargs={"poll_seconds": 5}, daemon=True)
    worker.start()
    assert theirs.recv(64) == b"GetFleetState\n"
    theirs.sendall(b"FleetState robotinoid:20 x:0 y:3 batteryvolt")
    theirs.sendall(b"age:19.6 charging:0")
    theirs.settimeout(5)
    received = b""
    while received.count(b"\n") < 2:
        received += theirs.recv(256)
    assert received.startswith(b"PushJob GotoPosition 51 1 20 13\n")
    theirs.close()
    worker.join(5)
    ours.close()
    assert not worker.is_alive()
