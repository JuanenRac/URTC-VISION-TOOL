# =============================================================================
# URTC-VISION-TOOL - vision_companion tests: test_remaining_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Refusals that the other tests do not reach: values that are not numbers, a plan that is not an object,
a datalake that answers with a status that is not a success without raising, the limits of a rule,
an identifier the simulated head does not know, and the module started as a program."""

import math
import runpy
import sys
from typing import Any

import numpy as np
import pytest

from vision_companion import calibration, export, inspection
from vision_companion.alignment import RoiStats
from vision_companion.urtc_thermal import CanMessage, SimulatedThermalHead, _shape


def test_a_calibration_refuses_an_offset_that_is_not_a_finite_number() -> None:
    for bad in (math.nan, math.inf, -math.inf):
        with pytest.raises(calibration.CalibrationError, match="offset_c must be finite"):
            calibration.Calibration(offset_c=bad)
    for bad in (0.0, -1.0, math.nan, math.inf):
        with pytest.raises(calibration.CalibrationError, match="gain must be a positive finite number"):
            calibration.Calibration(gain=bad)


def test_samples_need_a_source_name() -> None:
    with pytest.raises(export.ExportError, match="source_id must not be empty"):
        export.samples_from_report(inspection.Report.__new__(inspection.Report), 1_700_000_000_000, source_id="")


def test_a_status_that_is_not_a_success_is_refused_without_a_raise(monkeypatch: pytest.MonkeyPatch) -> None:
    class Answer:
        status = 302

        def __enter__(self) -> Any:
            return self

        def __exit__(self, *_: Any) -> None:
            return None

    class Opener:
        def open(self, *_: Any, **__: Any) -> Answer:
            return Answer()

    monkeypatch.setenv("UVIS_TOKEN", "t")
    monkeypatch.setattr(export, "_OPENER", Opener())
    with pytest.raises(export.ExportError, match="the datalake answered 302"):
        sample = {"sourceId": "a", "kind": "k", "timestamp": 1, "fields": {}}
        export.post_samples("https://datalake.example", [sample], "UVIS_TOKEN")


def test_a_plan_must_be_an_object_and_a_rule_must_be_an_object() -> None:
    for bad in (None, [], "plan", 3):
        with pytest.raises(inspection.PlanError, match="the plan must be a JSON object"):
            inspection.plan_from_dict(bad)
    plan = {"schema": inspection.SCHEMA, "profile": {"rules": {"pad": "hot"}}, "components": []}
    with pytest.raises(inspection.PlanError, match="rule 'pad' must be an object"):
        inspection.plan_from_dict(plan)


def stats(mean: float, hottest: float) -> RoiStats:
    return RoiStats(min_c=mean, max_c=hottest, mean_c=mean, pixel_count=4, p95_c=hottest)


def test_the_absolute_limits_of_a_rule_are_named_when_they_are_crossed() -> None:
    cold = inspection._judge(stats(20.0, 25.0), inspection.Rule(min_c=30.0), 20.0)
    hot = inspection._judge(stats(40.0, 90.0), inspection.Rule(max_c=80.0), 20.0)
    fine = inspection._judge(stats(40.0, 70.0), inspection.Rule(min_c=30.0, max_c=80.0), 20.0)
    assert cold[0] != fine[0] and any("below the minimum 30.0C" in line for line in cold[1])
    assert hot[0] != fine[0] and any("above the maximum 80.0C" in line for line in hot[1])
    assert not any("minimum" in line or "maximum" in line for line in fine[1])


def test_a_simulated_head_ignores_an_identifier_it_does_not_know() -> None:
    width, height = _shape("90640")
    head = SimulatedThermalHead(np.zeros((height, width)))
    assert head.handle(CanMessage(0x7FF)) == []
    assert head.handle(CanMessage(0x7FF, b"")) == []


def test_the_module_started_as_a_program_runs_the_command_line(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["vision_companion", "--help"])
    with pytest.raises(SystemExit) as stop:
        runpy.run_module("vision_companion", run_name="__main__")
    assert stop.value.code == 0
