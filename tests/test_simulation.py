import pytest

from robotino_charging import config
from robotino_charging.simulation import ROBOTS_NEEDED, FleetSimulation


@pytest.mark.parametrize("seed", range(20))
def test_fleet_stays_available(seed):
    sim = FleetSimulation(seed)
    for _ in range(300):
        sim.step()
        working = [r for r in sim.robots if r.working]
        charging = [r for r in sim.robots if not r.working]
        assert len(working) == ROBOTS_NEEDED
        assert len({r.task for r in working}) == ROBOTS_NEEDED and None not in {r.task for r in working}
        assert all(r.battery > 0 for r in sim.robots)
        assert len({r.charger_id for r in charging}) == len(charging)
        assert all(config.CHARGERS[r.charger_id].model == r.model for r in charging)
    assert sim.swaps > 0


def test_same_seed_gives_the_same_run():
    a, b = FleetSimulation(1), FleetSimulation(1)
    for _ in range(50):
        a.step()
        b.step()
    assert a.history == b.history


def test_dashboard_renders():
    dashboard = pytest.importorskip("robotino_charging.dashboard")
    sim = FleetSimulation(1)
    sim.step()
    assert dashboard.create_app(sim).layout is not None
    assert len(dashboard.battery_figure(sim).data) == 2
    assert len(dashboard.history_figure(sim).data) == len(sim.robots)
