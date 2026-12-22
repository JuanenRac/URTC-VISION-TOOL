# =============================================================================
# URTC-VISION-TOOL - vision_companion tests: test_cli_branch_gaps.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Refusals of the command line that the other tests do not reach: a capture that cannot be taken or calibrated, a frame
of the wrong shape, a calibration that does not apply, and the export of an inspection to a datalake."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from vision_companion import calibration, cli, export, slcan_link, urtc_thermal

PLAN = {
    "schema": 1,
    "profile": {
        "name": "after reflow",
        "ambient_c": 24.0,
        "rules": {"joint": {"expected_c": 60.0, "tolerance_c": 8.0}},
    },
    "components": [{"ref": "J1", "kind": "joint", "roi": [0, 0, 100, 100], "task": "reflow"}],
}
STATE = {"elapsed_ms": 0, "slots": [{"slot": 0, "roi": [0, 0, 60, 60], "occupied": True, "target_c": 200}]}


def write_json(path: Path, data: object) -> str:
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


def frame_file(path: Path, shape: tuple[int, ...] = (24, 32)) -> str:
    np.save(path, np.full(shape, 25.0, dtype=np.float32))
    return str(path)


class RefusingCalibration(calibration.Calibration):
    def apply(self, frame):  # type: ignore[override]
        raise calibration.CalibrationError("the calibration does not fit this frame")


def refusing_calibration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "load_calibration", lambda path: RefusingCalibration())


def test_a_capture_refuses_a_negative_number_of_retries(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        cli.main(["capture", "--port", "socket://127.0.0.1:1", "--chunk-retries", "-1", "--out", str(tmp_path / "o")])
        == cli.EXIT_BAD_INPUT
    )
    assert "--chunk-retries cannot be negative" in capsys.readouterr().err


def test_a_capture_with_a_calibration_file_that_is_wrong_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad = tmp_path / "cal.json"
    bad.write_text("not json", encoding="utf-8")
    assert (
        cli.main(["capture", "--port", "socket://127.0.0.1:1", "--calibration", str(bad), "--out", str(tmp_path / "o")])
        == cli.EXIT_BAD_INPUT
    )
    assert "error:" in capsys.readouterr().err


def test_a_link_that_fails_and_a_head_that_gives_no_image_end_a_capture_with_their_own_codes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def no_link(*_args, **_kwargs):
        raise slcan_link.LinkError("the adapter does not answer")

    monkeypatch.setattr(slcan_link, "capture", no_link)
    assert cli.main(["capture", "--port", "p", "--out", str(tmp_path / "o")]) == cli.EXIT_BAD_INPUT
    assert "the adapter does not answer" in capsys.readouterr().err

    def no_image(*_args, **_kwargs):
        raise urtc_thermal.ThermalProtocolError("the chunk 3 was never answered")

    monkeypatch.setattr(slcan_link, "capture", no_image)
    assert cli.main(["capture", "--port", "p", "--out", str(tmp_path / "o")]) == cli.EXIT_NO_DATA
    assert "did not deliver an image" in capsys.readouterr().err


def test_a_calibration_that_does_not_fit_the_captured_frame_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(slcan_link, "capture", lambda *_a, **_k: np.full((24, 32), 25.0, dtype=np.float32))
    refusing_calibration(monkeypatch)
    assert (
        cli.main(["capture", "--port", "p", "--calibration", "any.json", "--out", str(tmp_path / "o")])
        == cli.EXIT_BAD_INPUT
    )
    assert "does not fit this frame" in capsys.readouterr().err


def test_an_inspection_refuses_a_stack_of_frames_and_a_calibration_that_does_not_fit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = write_json(tmp_path / "plan.json", PLAN)
    assert cli.main(["inspect", plan, "--frame", frame_file(tmp_path / "stack.npy", (3, 24, 32))]) == cli.EXIT_BAD_INPUT
    refusing_calibration(monkeypatch)
    assert (
        cli.main(["inspect", plan, "--frame", frame_file(tmp_path / "f.npy"), "--calibration", "any.json"])
        == cli.EXIT_BAD_INPUT
    )


def test_an_inspection_posts_its_samples_to_the_datalake_and_a_refusal_ends_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    plan = write_json(tmp_path / "plan.json", PLAN)
    frame = frame_file(tmp_path / "f.npy")
    posted: list[int] = []
    monkeypatch.setattr(
        export, "post_samples", lambda url, samples, token_env: posted.append(len(samples)) or len(samples)
    )
    cli.main(
        ["inspect", plan, "--frame", frame, "--timestamp-ms", "1735689600000", "--datalake", "https://datalake.example"]
    )
    assert posted and "datalake accepted" in capsys.readouterr().out

    def refused(*_args, **_kwargs):
        raise export.ExportError("the datalake answered 500")

    monkeypatch.setattr(export, "post_samples", refused)
    assert cli.main(["inspect", plan, "--frame", frame, "--datalake", "https://datalake.example"]) == cli.EXIT_BAD_INPUT


def test_a_rack_check_refuses_a_stack_of_frames_and_a_calibration_that_does_not_fit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = write_json(tmp_path / "state.json", STATE)
    assert (
        cli.main(["rack-check", state, "--frame", frame_file(tmp_path / "stack.npy", (3, 24, 32))])
        == cli.EXIT_BAD_INPUT
    )
    refusing_calibration(monkeypatch)
    assert (
        cli.main(["rack-check", state, "--frame", frame_file(tmp_path / "f.npy"), "--calibration", "any.json"])
        == cli.EXIT_BAD_INPUT
    )


def test_a_rack_watch_refuses_one_frame_and_a_calibration_that_does_not_fit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state = write_json(tmp_path / "state.json", STATE)
    assert cli.main(["rack-watch", state, "--frames", frame_file(tmp_path / "one.npy")]) == cli.EXIT_BAD_INPUT
    refusing_calibration(monkeypatch)
    assert (
        cli.main(
            [
                "rack-watch",
                state,
                "--frames",
                frame_file(tmp_path / "stack.npy", (3, 24, 32)),
                "--calibration",
                "any.json",
            ]
        )
        == cli.EXIT_BAD_INPUT
    )
