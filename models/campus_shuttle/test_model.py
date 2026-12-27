"""Checks of the campus shuttle model."""

import pytest
from model import Bus, CampusShuttle, Student


@pytest.mark.parametrize("hold", [False, True])
def test_no_student_is_lost(hold):
    model = CampusShuttle(hold=hold, rng=1)
    for _ in range(300):
        model.run_for(1)
        waiting = sum(len(s.queue) for s in model.stop_at.values())
        riding = sum(len(b.riders) for b in model.agents_by_type[Bus])
        assert len(model.agents_by_type[Student]) == waiting + riding
        assert all(
            len(b.riders) <= model.bus_capacity for b in model.agents_by_type[Bus]
        )
        for cell, stop in model.stop_at.items():
            at_stop = [a for a in cell.agents if isinstance(a, Student)]
            assert set(at_stop) == set(stop.queue)
    assert len(model.waits) == model.trips_finished + riding


def test_same_seed_gives_the_same_run():
    frames = []
    for _ in range(2):
        model = CampusShuttle(rng=7)
        model.run_for(200)
        frames.append(model.datacollector.get_model_vars_dataframe())
    assert frames[0].equals(frames[1])


def test_running_in_pieces_changes_nothing():
    whole, pieces = CampusShuttle(rng=3), CampusShuttle(rng=3)
    whole.run_for(200)
    for _ in range(400):
        pieces.run_for(0.5)
    assert whole.waits == pieces.waits
    assert whole.datacollector.model_vars == pieces.datacollector.model_vars


def test_holding_keeps_the_gaps_regular():
    spread = {}
    for hold in (False, True):
        model = CampusShuttle(hold=hold, rng=5)
        model.run_for(600)
        spread[hold] = model.headway_variation()
    assert spread[True] < spread[False]
