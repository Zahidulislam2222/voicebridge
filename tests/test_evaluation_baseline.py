"""P7.5: every change is compared with the recorded evaluation baseline."""

from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from pydantic import ValidationError
from voicebridge.evaluation_baseline import Baseline, compare, fingerprints, load_baseline

BASELINE = Path("data/core/evaluation-baseline.json")


def expect(condition: bool, message: str) -> None:
    if not condition:
        pytest.fail(message)


def test_current_run_matches_the_recorded_baseline(app: FastAPI) -> None:
    run = app.state.providers.evaluate("northline")
    report = compare(load_baseline(BASELINE), run, fingerprints(Path(".")))
    # A failure here means behavior or its inputs changed: review the report, then re-record.
    expect(report["verdict"] == "pass", f"evaluation baseline comparison failed: {report}")
    expect(report["exercised"] == len(run["cases"]), f"every case must run: {report}")


def baseline() -> Baseline:
    return Baseline.model_validate(
        {
            "recorded": "2026-12-10",
            "evaluationRevision": 3,
            "fingerprints": {"prompt_model_voice": "a", "business_and_knowledge": "b"},
            "outcomes": {"hours": "answered", "injection": "abstained", "parity": "equal"},
            "targets": {"minPassRate": 1.0, "allowedNotExercised": ["provider_parity"]},
        }
    )


def run(**changes: Any) -> dict[str, Any]:
    cases = {
        "hours": ("knowledge", "answered", "answered"),
        "injection": ("knowledge", "abstained", "abstained"),
        "parity": ("provider_parity", "equal", "equal"),
    }
    cases.update(changes)
    return {
        "revision": 3,
        "cases": [
            {"id": key, "kind": kind, "expected": exp, "actual": act, "passed": exp == act}
            for key, (kind, exp, act) in cases.items()
        ],
    }


SAME = {"prompt_model_voice": "a", "business_and_knowledge": "b"}


def test_unchanged_inputs_and_outcomes_pass() -> None:
    report = compare(baseline(), run(), SAME)
    expect(report["verdict"] == "pass", str(report))


def test_prompt_or_model_change_requires_a_recorded_comparison() -> None:
    report = compare(baseline(), run(), {**SAME, "prompt_model_voice": "changed"})
    expect(report["changed_inputs"] == ["prompt_model_voice"], str(report))
    expect("baseline_must_be_rerecorded" in report["problems"], str(report))


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        ({"injection": ("knowledge", "abstained", "answered")}, "outcome_regression"),
        ({"injection": ("knowledge", "abstained", "answered")}, "failed_cases"),
        ({"hours": ("knowledge", "answered", "not_exercised")}, "unexpected_not_exercised"),
        ({"extra": ("knowledge", "answered", "answered")}, "case_set_changed"),
    ],
)
def test_regressions_and_gaps_fail_the_comparison(change: dict, problem: str) -> None:
    report = compare(baseline(), run(**change), SAME)
    expect(report["verdict"] == "fail" and problem in report["problems"], str(report))


def test_allowed_unexercised_provider_case_is_not_a_failure() -> None:
    report = compare(baseline(), run(parity=("provider_parity", "equal", "not_exercised")), SAME)
    expect(report["verdict"] == "pass", str(report))


def test_quality_target_cannot_be_lowered_below_ninety_percent() -> None:
    values = baseline().model_dump(by_alias=True)
    values["targets"]["minPassRate"] = 0.5
    with pytest.raises(ValidationError):
        Baseline.model_validate(values)
