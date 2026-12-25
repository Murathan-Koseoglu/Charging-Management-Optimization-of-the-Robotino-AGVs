"""TCP server that the Robotino Fleet interface connects to.

    python -m robotino_charging.server --host 0.0.0.0
"""
import argparse
import logging
import socket
import time

from . import config
from .fleet import GET_FLEET_STATE, parse_fleet_state
from .manager import ChargingManager

log = logging.getLogger(__name__)


def handle(conn: socket.socket, manager: ChargingManager, poll_seconds=config.POLL_SECONDS, clock=time.monotonic):
    """Poll one fleet connection until it closes and send the manager's commands."""
    conn.settimeout(min(0.2, poll_seconds))
    pending = ""
    next_poll = clock()
    while True:
        if clock() >= next_poll:
            conn.sendall(GET_FLEET_STATE.encode())
            next_poll = clock() + poll_seconds
        try:
            data = conn.recv(4096)
            if not data:
                return
            pending += data.decode("utf-8", errors="replace")
            *messages, pending = pending.split("\n")
        except TimeoutError:
            # Nothing more is coming: treat the rest as one message without a line end.
            messages, pending = [pending], ""
        for message in messages:
            robots = parse_fleet_state(message.strip())
            for command in manager.update(robots, clock()) if robots else ():
                conn.sendall(command.encode())


def serve(host="127.0.0.1", port=config.PORT):
    manager = ChargingManager()
    with socket.create_server((host, port)) as server:
        log.info("Waiting for the fleet on %s:%s", host, port)
        while True:
            conn, address = server.accept()
            log.info("Fleet connected from %s", address)
            with conn:
                try:
                    handle(conn, manager)
                except OSError as error:
                    log.error("Connection lost: %s", error)
            log.info("Fleet disconnected")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1", help="0.0.0.0 accepts other machines")
    parser.add_argument("--port", type=int, default=config.PORT)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        serve(args.host, args.port)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
