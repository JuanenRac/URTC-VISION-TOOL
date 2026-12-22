# =============================================================================
# URTC-VISION-TOOL - vision_companion tests: test_rack_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The exact limits of the rack verdicts (to the hundredth of a degree and to the millisecond), the values the state
of a rack must refuse, the rule of three steady readings before a swap and the numbers the rack simulator refuses
or keeps."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from vision_companion import cli, rack_check, rack_watch
from vision_companion.rack_check import RackCheckError

AMBIENT = 24.0


def frame_with_tip(temperature: float) -> np.ndarray:
    frame = np.full((24, 32), AMBIENT, dtype=np.float32)
    frame[0:3, 0:3] = temperature
    return frame


def one_slot(**changes: object) -> dict:
    slot = {"slot": 0, "roi": [0, 0, 60, 60], "occupied": True, "target_c": 100}
    slot.update(changes)
    return {"elapsed_ms": 0, "slots": [slot]}


@pytest.mark.parametrize(("measured", "elapsed", "verdict"), [
    (85.0, 0, rack_check.REACHED),            # exactly the target minus the tolerance
    (84.99, 0, rack_check.HEATING),
    (84.99, 59_999, rack_check.HEATING),
    (84.99, 60_000, rack_check.NOT_REACHED),  # exactly the time allowed
    (125.0, 0, rack_check.REACHED),           # exactly the target plus the overshoot
    (125.01, 0, rack_check.OVERSHOOT),
    (math.inf, 0, rack_check.OVERSHOOT),
])
def test_a_heated_tip_is_judged_at_the_exact_limits(measured: float, elapsed: int, verdict: str) -> None:
    assert rack_check.verify_slot(True, 100, measured, AMBIENT, elapsed) == verdict


@pytest.mark.parametrize(("occupied", "commanded", "measured", "verdict"), [
    (False, 0, 64.0, rack_check.EMPTY_OK),    # exactly forty degrees over the ambient
    (False, 0, 64.01, rack_check.EMPTY_HOT),
    (True, 0, 84.0, rack_check.IDLE_OK),      # exactly sixty degrees over the ambient
    (True, 0, 84.01, rack_check.IDLE_HOT),
])
def test_an_unheated_slot_is_judged_at_the_exact_limits(
    occupied: bool, commanded: int, measured: float, verdict: str,
) -> None:
    assert rack_check.verify_slot(occupied, commanded, measured, AMBIENT, 0) == verdict


def test_a_reading_that_is_not_a_number_is_unknown_whatever_the_slot_holds() -> None:
    for occupied, commanded in ((True, 100), (False, 0), (True, 0)):
        assert rack_check.verify_slot(occupied, commanded, None, AMBIENT, 0) == rack_check.UNKNOWN
        assert rack_check.verify_slot(occupied, commanded, math.nan, AMBIENT, 0) == rack_check.UNKNOWN


@pytest.mark.parametrize("elapsed", [True, False, 5.0, -1, "5", None, [5]])
def test_the_elapsed_time_must_be_a_whole_number_of_milliseconds(elapsed: object) -> None:
    with pytest.raises(RackCheckError, match="elapsed_ms must be a whole number"):
        rack_check.check_rack(frame_with_tip(90.0), {"elapsed_ms": elapsed, "slots": []}, 640, 480)


def test_a_state_without_slots_is_a_rack_with_nothing_to_judge() -> None:
    assert rack_check.check_rack(frame_with_tip(90.0), {"slots": []}, 640, 480) == []
    with pytest.raises(RackCheckError, match="needs a list of slots"):
        rack_check.check_rack(frame_with_tip(90.0), {"slots": {}}, 640, 480)


@pytest.mark.parametrize("occupied", ["false", "true", "yes", None, [], {}])
def test_occupied_must_be_a_real_true_or_false(occupied: object) -> None:
    with pytest.raises(RackCheckError, match="occupied must be true or false"):
        rack_check.check_rack(frame_with_tip(90.0), one_slot(occupied=occupied), 640, 480, AMBIENT)


@pytest.mark.parametrize("target", [math.nan, math.inf, -math.inf, None, [1], {}, "hot", ""])
def test_a_target_that_is_not_a_whole_temperature_is_refused(target: object) -> None:
    with pytest.raises(RackCheckError, match="a slot needs slot"):
        rack_check.check_rack(frame_with_tip(90.0), one_slot(target_c=target), 640, 480, AMBIENT)


@pytest.mark.parametrize("slot", [5, None, "text", [1, 2, 3, 4]])
def test_a_slot_that_is_not_an_object_with_a_region_is_refused(slot: object) -> None:
    with pytest.raises(RackCheckError, match="a slot needs slot"):
        rack_check.check_rack(frame_with_tip(90.0), {"slots": [slot]}, 640, 480, AMBIENT)


@pytest.mark.parametrize("roi", [[0, 0, 1], [], None, "0,0,60,60", [10, 10, 10, 10], [0, 0, 60, 60, 1]])
def test_a_region_that_is_not_four_numbers_of_a_box_is_refused(roi: object) -> None:
    with pytest.raises(RackCheckError, match="a slot needs slot"):
        rack_check.check_rack(frame_with_tip(90.0), one_slot(roi=roi), 640, 480, AMBIENT)


def test_a_frame_without_a_single_number_leaves_every_slot_unknown() -> None:
    frame = np.full((24, 32), np.nan, dtype=np.float32)
    results = rack_check.check_rack(frame, one_slot(), 640, 480)
    assert [r.verdict for r in results] == [rack_check.UNKNOWN] and results[0].measured_c is None


def test_the_result_names_the_slot_with_its_reading_rounded_and_its_fault() -> None:
    results = rack_check.check_rack(frame_with_tip(90.123456), one_slot(target_c=100), 640, 480, AMBIENT)
    document = rack_check.results_to_dict(results, AMBIENT)
    assert document["faults"] == 0 and document["ambient_c"] == AMBIENT
    assert document["slots"][0]["measured_c"] == 90.12 and document["slots"][0]["fault"] is False
    hot = rack_check.check_rack(frame_with_tip(200.0), one_slot(target_c=100), 640, 480, AMBIENT)
    assert rack_check.results_to_dict(hot)["faults"] == 1 and rack_check.results_to_dict(hot)["ambient_c"] is None
    assert rack_check.results_to_dict([])["slots"] == []


def history(occupied: bool, target: int, *verdicts: str) -> rack_watch.SlotHistory:
    result = rack_watch.SlotHistory(0, occupied, target)
    result.verdicts.extend(verdicts)
    return result


def test_a_swap_needs_three_steady_readings_in_a_row() -> None:
    assert history(True, 100).swap_state == "swap_wait" and history(True, 100).final == rack_check.UNKNOWN
    assert history(True, 100, "reached", "reached").swap_state == "swap_wait"
    assert history(True, 100, "reached", "reached", "reached").swap_state == "swap_ok"
    assert history(True, 100, "heating", "reached", "reached", "reached").swap_state == "swap_ok"
    assert history(True, 100, "reached", "reached", "heating").swap_state == "swap_wait"
    assert history(True, 100, "reached", "heating", "reached").swap_state == "swap_wait"


def test_a_fault_at_the_end_blocks_the_swap_even_after_steady_readings() -> None:
    for fault in sorted(rack_check.FAULTS):
        assert history(True, 100, "reached", "reached", "reached", fault).swap_state == "swap_blocked", fault
    # only the last reading counts as a fault
    assert history(True, 100, "overshoot", "reached", "reached", "reached").swap_state == "swap_ok"


def test_a_tip_that_is_not_ordered_to_heat_is_steady_when_it_stays_cool() -> None:
    assert history(True, 0, "idle_ok", "idle_ok", "idle_ok").swap_state == "swap_ok"
    assert history(True, 0, "reached", "reached", "reached").swap_state == "swap_wait"
    assert history(True, 0, "idle_ok", "idle_ok", "still_hot").swap_state == "swap_blocked"


def test_the_series_gives_the_time_of_the_first_reading_at_the_target_and_the_time_allowed_runs_out() -> None:
    frames = np.full((3, 24, 32), AMBIENT, dtype=np.float32)
    frames[0:2, 0:3, 0:3] = 20.0          # the tip is cold at 0 s and 30 s
    frames[2, 0:3, 0:3] = 100.0           # and has reached the target at 60 s
    cold = rack_watch.watch(frames[:2], one_slot(), 640, 480, 30_000, AMBIENT)
    assert cold[0].verdicts == [rack_check.HEATING, rack_check.HEATING] and cold[0].reached_at_ms is None
    late = np.full((3, 24, 32), 20.0, dtype=np.float32)
    timed_out = rack_watch.watch(late, one_slot(), 640, 480, 30_000, AMBIENT)
    # the third frame is taken at 60 000 ms
    assert timed_out[0].verdicts == [rack_check.HEATING, rack_check.HEATING, rack_check.NOT_REACHED]
    reached = rack_watch.watch(frames, one_slot(), 640, 480, 30_000, AMBIENT)
    assert reached[0].verdicts[-1] == rack_check.REACHED and reached[0].reached_at_ms == 60_000


def test_the_state_of_the_series_is_not_changed_by_the_watch() -> None:
    state = one_slot()
    state["elapsed_ms"] = 99
    rack_watch.watch(np.full((2, 24, 32), AMBIENT, dtype=np.float32), state, 640, 480, 1000, AMBIENT)
    assert state["elapsed_ms"] == 99


@pytest.mark.parametrize("frames", [np.zeros((0, 24, 32)), np.zeros((1, 1, 24, 32)), np.zeros((24, 32)), np.zeros(5)])
def test_a_series_must_be_a_stack_of_frames(frames: np.ndarray) -> None:
    with pytest.raises(RackCheckError, match="stack of"):
        rack_watch.watch(frames, one_slot(), 640, 480, 1000)


@pytest.mark.parametrize("interval", [True, False, 0, -1, 1.5, 5.0, "5", None])
def test_the_interval_must_be_a_positive_whole_number_of_milliseconds(interval: object) -> None:
    with pytest.raises(RackCheckError, match="interval must be a positive whole number"):
        rack_watch.watch(np.zeros((2, 24, 32)), one_slot(), 640, 480, interval)


def test_the_summary_counts_the_slots_that_ended_in_a_fault() -> None:
    histories = [
        history(True, 100, "reached"), history(True, 100, "overshoot"), history(False, 0, "heater_in_empty_slot"),
    ]
    document = rack_watch.histories_to_dict(histories, 2500)
    assert document["faults"] == 2 and document["interval_ms"] == 2500 and document["schema"] == 1
    assert [slot["swap"] for slot in document["slots"]] == ["swap_wait", "swap_blocked", "swap_blocked"]
    assert rack_watch.histories_to_dict([], 5) == {"schema": 1, "interval_ms": 5, "faults": 0, "slots": []}


@pytest.mark.parametrize(("count", "interval"), [(-1, 5), (0, 5), (3, 0), (3, -5)])
def test_the_simulator_refuses_a_count_or_an_interval_that_is_not_positive(count: int, interval: int) -> None:
    with pytest.raises(RackCheckError, match="count and interval must be positive"):
        rack_watch.simulate(one_slot(), "healthy", count, interval, 640, 480)


@pytest.mark.parametrize("target", [math.nan, math.inf, "abc", None, [1]])
def test_the_simulator_refuses_a_target_that_is_not_a_whole_temperature(target: object) -> None:
    with pytest.raises(RackCheckError, match="whole target_c"):
        rack_watch.simulate(one_slot(target_c=target), "healthy", 3, 5, 640, 480)


def test_the_simulator_refuses_a_slot_that_is_not_an_object_or_has_no_region() -> None:
    with pytest.raises(RackCheckError, match="whole target_c"):
        rack_watch.simulate({"slots": [5]}, "healthy", 3, 5, 640, 480)
    with pytest.raises(RackCheckError, match="needs a roi"):
        rack_watch.simulate({"slots": [{"slot": 0, "target_c": 5}]}, "healthy", 3, 5, 640, 480)
    with pytest.raises(RackCheckError, match="needs a roi"):
        rack_watch.simulate({"slots": [{"slot": 0, "target_c": 5, "roi": [1, 2]}]}, "healthy", 3, 5, 640, 480)
    with pytest.raises(RackCheckError, match="needs a list of slots"):
        rack_watch.simulate([], "healthy", 3, 5, 640, 480)


def test_a_rack_without_slots_is_a_frame_of_the_ambient_in_every_scenario() -> None:
    for scenario in rack_watch.SCENARIOS:
        frames = rack_watch.simulate({"slots": []}, scenario, 2, 5, 640, 480)
        assert frames.shape == (2, 24, 32) and abs(float(frames.mean()) - AMBIENT) < 0.1, scenario


def test_the_cell_of_a_region_is_clamped_to_the_sensor() -> None:
    assert rack_watch._thermal_cell([-100, -100, -50, -50], 640, 480, 32, 24) == (0, 0)
    assert rack_watch._thermal_cell([700, 500, 900, 600], 640, 480, 32, 24) == (31, 23)
    assert rack_watch._thermal_cell([0, 0, 640, 480], 640, 480, 32, 24) == (16, 12)


def test_the_simulated_tips_end_where_each_scenario_says() -> None:
    state = {"slots": [
        {"slot": 0, "roi": [0, 0, 60, 60], "occupied": True, "target_c": 200},
        {"slot": 1, "roi": [300, 0, 360, 60], "occupied": False, "target_c": 0},
    ]}
    healthy = rack_watch.simulate(state, "healthy", 20, 10_000, 640, 480)
    assert abs(float(healthy[-1, 1, 1]) - 200.0) < 2.0 and abs(float(healthy[-1, 1, 16]) - AMBIENT) < 2.0
    overshoot = rack_watch.simulate(state, "overshoot", 20, 10_000, 640, 480)
    assert abs(float(overshoot[-1, 1, 1]) - 240.0) < 2.0
    empty = rack_watch.simulate(state, "heater_in_empty_slot", 20, 10_000, 640, 480)
    assert abs(float(empty[-1, 1, 16]) - 150.0) < 2.0
    dead = rack_watch.simulate(state, "dead_region", 5, 10_000, 640, 480)
    assert bool(np.isnan(dead[:, 1, 1]).all()) and bool(np.isfinite(dead[:, 12:, :]).all())


def test_a_tip_that_is_not_ordered_to_heat_stays_at_the_ambient_with_a_little_noise() -> None:
    frames = rack_watch.simulate(one_slot(target_c=0), "healthy", 10, 10_000, 640, 480, seed=7)
    assert float(np.abs(frames - AMBIENT).max()) < 1.0
    assert float(frames.std()) > 0.0


@pytest.mark.parametrize("state", [5, None, 1.5, True, [], "abc", [[1, 2]]])
def test_a_state_that_is_not_an_object_is_refused_by_the_watch_with_a_reason(state: object) -> None:
    with pytest.raises(RackCheckError, match="needs a list of slots"):
        rack_watch.watch(np.full((2, 24, 32), AMBIENT, dtype=np.float32), state, 640, 480, 1000)


@pytest.mark.parametrize("content", ["5", "null", "true", "1.5", '"abc"', "[]"])
def test_the_watch_command_ends_with_bad_input_when_the_state_file_is_not_an_object(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], content: str,
) -> None:
    state_path, frames_path = tmp_path / "state.json", tmp_path / "frames.npy"
    state_path.write_text(content, encoding="utf-8")
    np.save(frames_path, np.full((2, 24, 32), AMBIENT, dtype=np.float32))
    assert cli.main(["rack-watch", str(state_path), "--frames", str(frames_path)]) == cli.EXIT_BAD_INPUT
    assert "error:" in capsys.readouterr().err
