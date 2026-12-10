# =============================================================================
# URTC-VISION-TOOL - tests of vision_companion: test_urtc_thermal_repeated_frames.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A repeated or late frame of the thermal image (the frames carry no index) neither aborts the capture
nor ends up in the wrong pixels."""
from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pytest

from vision_companion import urtc_thermal as ut


def _truth() -> np.ndarray:
    return (np.arange(24 * 32, dtype=np.float32) / np.float32(10.0)).reshape(24, 32)


def capture(mangle: Callable[[list[ut.CanMessage], dict], list[ut.CanMessage]], **options: int) -> np.ndarray:
    head = ut.SimulatedThermalHead(_truth())
    inbox: list[ut.CanMessage] = []
    state: dict = {"step": 0}

    def send(message: ut.CanMessage) -> None:
        inbox.extend(head.handle(message))

    def receive() -> list[ut.CanMessage]:
        out = list(inbox)
        inbox.clear()
        return mangle(out, state)

    return ut.read_frame(send=send, receive=receive, **options)


def _chunks(messages: list[ut.CanMessage]) -> list[ut.CanMessage]:
    # the data, not the check of a chunk
    return [m for m in messages if m.arbitration_id == ut.CAN_ID_CALIBRATED_CHUNK and len(m.data) == 8]


@pytest.mark.parametrize("which", [0, 1, 3])
@pytest.mark.parametrize("on_chunk", [0, 20, 47])
def test_a_repeated_frame_is_asked_for_again_and_the_image_is_right(which: int, on_chunk: int) -> None:
    def repeat(out: list[ut.CanMessage], state: dict) -> list[ut.CanMessage]:
        chunk = _chunks(out)
        if chunk:
            if state["step"] == on_chunk:
                out = chunk[:which + 1] + chunk[which:]
            state["step"] += 1
        return out

    assert np.allclose(capture(repeat), _truth())


def test_a_late_frame_of_a_lost_attempt_never_lands_in_the_next_chunk() -> None:
    def late(out: list[ut.CanMessage], state: dict) -> list[ut.CanMessage]:
        chunk = _chunks(out)
        if chunk and state["step"] == 0:
            state.update(step=1, held=chunk[3])
            return chunk[:3]
        if chunk and state["step"] == 1:
            state["step"] = 2
            return [state["held"], *chunk]
        return out

    assert np.allclose(capture(late, chunk_retries=2), _truth())


def test_a_frame_that_trails_the_last_chunk_is_noticed() -> None:
    def trailing(out: list[ut.CanMessage], state: dict) -> list[ut.CanMessage]:
        chunk = _chunks(out)
        if chunk:
            state["step"] += 1
            if state["step"] == 48:
                state["held"] = chunk[3]
                return [chunk[0], chunk[0], chunk[1], chunk[2]]  # a repeat inside, so the fourth frame comes late
        if not out and "held" in state:
            return [state.pop("held")]
        return out

    assert np.allclose(capture(trailing), _truth())


def test_a_bus_that_always_repeats_ends_with_an_error() -> None:
    def always(out: list[ut.CanMessage], state: dict) -> list[ut.CanMessage]:
        chunk = _chunks(out)
        return chunk + chunk[-1:] if chunk else out

    with pytest.raises(ut.ThermalProtocolError, match="repeats frames"):
        capture(always)
