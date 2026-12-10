# =============================================================================
# URTC-VISION-TOOL - tests/test_urtc_thermal_checks.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The index and CRC of each chunk of the calibrated image, against a simulated head with and without the check."""
from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pytest

from vision_companion import urtc_thermal as ut

Fault = Callable[[ut.CanMessage, list[ut.CanMessage]], list[ut.CanMessage]]


def _truth() -> np.ndarray:
    return (np.arange(32 * 24, dtype=np.float32).reshape(24, 32) / 10.0) + 20.0


def _capture(head: ut.SimulatedThermalHead, fault: Fault | None = None,
             **options) -> tuple[np.ndarray, list[ut.CanMessage]]:
    inbox: list[ut.CanMessage] = []
    sent: list[ut.CanMessage] = []

    def send(message: ut.CanMessage) -> None:
        sent.append(message)
        answers = head.handle(message)
        inbox.extend(fault(message, answers) if fault else answers)

    def receive() -> list[ut.CanMessage]:
        got = list(inbox)
        inbox.clear()
        return got

    return ut.read_frame(send=send, receive=receive, **options), sent


def _checks(sent: list[ut.CanMessage]) -> int:
    return sum(1 for m in sent if m.arbitration_id == ut.CAN_ID_CALIBRATED_REQUEST and len(m.data) == 2)


def _is_data_request(message: ut.CanMessage, index: int) -> bool:
    return message.arbitration_id == ut.CAN_ID_CALIBRATED_REQUEST and message.data == bytes([index])


def test_the_crc_is_ccitt_false():
    assert ut.chunk_crc(ord("1"), b"23456789") == 0x29B1


def test_every_chunk_is_checked_with_a_head_that_has_the_check():
    got, sent = _capture(ut.SimulatedThermalHead(_truth()))
    assert np.allclose(got, _truth())
    assert _checks(sent) == 48


def test_a_head_with_the_earlier_firmware_is_asked_once_and_read_as_before():
    got, sent = _capture(ut.SimulatedThermalHead(_truth(), answers_checks=False))
    assert np.allclose(got, _truth())
    assert _checks(sent) == 1


def test_the_check_can_be_left_out():
    got, sent = _capture(ut.SimulatedThermalHead(_truth()), check_chunks=False)
    assert np.allclose(got, _truth())
    assert _checks(sent) == 0


@pytest.mark.parametrize("spoil", [
    lambda frames: [frames[0], frames[0], frames[2], frames[3]],   # one frame lost and another repeated: still four
    lambda frames: [frames[1], frames[0], frames[2], frames[3]],   # two frames out of order
])
def test_four_frames_that_are_not_the_chunk_are_noticed_and_asked_again(spoil):
    spoiled = []

    def fault(message: ut.CanMessage, answers: list[ut.CanMessage]) -> list[ut.CanMessage]:
        if _is_data_request(message, 5) and not spoiled:
            spoiled.append(True)
            return spoil(answers)
        return answers

    got, _sent = _capture(ut.SimulatedThermalHead(_truth()), fault)
    assert spoiled and np.allclose(got, _truth())


def test_a_lost_check_is_asked_again():
    lost = []

    def fault(message: ut.CanMessage, answers: list[ut.CanMessage]) -> list[ut.CanMessage]:
        if len(message.data) == 2 and message.data[0] == 7 and not lost:
            lost.append(True)
            return []
        return answers

    got, sent = _capture(ut.SimulatedThermalHead(_truth()), fault)
    assert lost and np.allclose(got, _truth())
    assert _checks(sent) == 49


def test_a_chunk_that_never_matches_ends_the_capture_with_an_error():
    def fault(message: ut.CanMessage, answers: list[ut.CanMessage]) -> list[ut.CanMessage]:
        if _is_data_request(message, 3):
            return [answers[1], answers[0], answers[2], answers[3]]
        return answers

    with pytest.raises(ut.ThermalProtocolError, match="does not match"):
        _capture(ut.SimulatedThermalHead(_truth()), fault)
