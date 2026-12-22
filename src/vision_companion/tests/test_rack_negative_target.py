# =============================================================================
# URTC-VISION-TOOL - vision_companion tests: test_rack_negative_target.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A negative target_c is refused by the rack check, the rack watch and the rack simulator."""
from __future__ import annotations

import numpy as np
import pytest

from vision_companion import rack_check, rack_watch
from vision_companion.rack_check import RackCheckError


def state_with(target: int, occupied: bool = True) -> dict:
    return {"elapsed_ms": 0, "slots": [{"slot": 0, "roi": [0, 0, 60, 60], "occupied": occupied, "target_c": target}]}


@pytest.mark.parametrize("occupied", [True, False])
def test_check_rack_refuses_a_negative_target(occupied: bool) -> None:
    thermal = np.full((24, 32), 24.0, dtype=np.float32)
    with pytest.raises(RackCheckError, match="negative"):
        rack_check.check_rack(thermal, state_with(-5, occupied), 640, 480)


def test_check_rack_still_accepts_zero_and_positive_targets() -> None:
    thermal = np.full((24, 32), 24.0, dtype=np.float32)
    assert rack_check.check_rack(thermal, state_with(0), 640, 480)[0].commanded_c == 0
    assert rack_check.check_rack(thermal, state_with(100), 640, 480)[0].commanded_c == 100


def test_the_watch_refuses_a_negative_target() -> None:
    frames = np.full((3, 24, 32), 24.0, dtype=np.float32)
    with pytest.raises(RackCheckError, match="negative"):
        rack_watch.watch(frames, state_with(-1), 640, 480, 1000)


def test_the_simulator_refuses_a_negative_target() -> None:
    with pytest.raises(RackCheckError, match="negative"):
        rack_watch.simulate(state_with(-20), "healthy", 3, 1000, 640, 480)
