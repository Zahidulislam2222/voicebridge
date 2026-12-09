"""Compare an evaluation run with the recorded baseline (P7.5).

The baseline records which prompt/model/knowledge inputs produced which case outcomes. Any change
to those inputs changes a fingerprint, so a release must show the comparison and re-record the
baseline on purpose instead of silently accepting new behavior.
"""

import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

# Inputs whose change can alter answers, bookings or refusals.
FINGERPRINT_SOURCES = {
    "business_and_knowledge": "data/core/business.json",
    "prompt_model_voice": "config/provider-profiles.json",
    "evaluation_cases": "data/core/evaluations.json",
}


class QualityTargets(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    min_pass_rate: float = Field(alias="minPassRate", ge=0.9, le=1)
    # Cases that need a live provider may stay unexercised in deterministic runs, nothing else.
    allowed_not_exercised: list[str] = Field(alias="allowedNotExercised")


class Baseline(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    recorded: str
    evaluation_revision: int = Field(alias="evaluationRevision", ge=1)
    fingerprints: dict[str, str]
    outcomes: dict[str, str]
    targets: QualityTargets


def fingerprints(root: Path) -> dict[str, str]:
    result = {}
    for name, relative in FINGERPRINT_SOURCES.items():
        value = json.loads((root / relative).read_text(encoding="utf-8"))
        canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        result[name] = hashlib.sha256(canonical.encode()).hexdigest()
    return result


def load_baseline(path: Path) -> Baseline:
    return Baseline.model_validate_json(path.read_text(encoding="utf-8"))


def compare(baseline: Baseline, run: dict[str, Any], current: dict[str, str]) -> dict[str, Any]:
    cases = {case["id"]: case for case in run["cases"]}
    allowed = baseline.targets.allowed_not_exercised

    def skipped(case: dict[str, Any]) -> bool:
        return case["actual"] == "not_exercised" and case["kind"] in allowed

    regressions = sorted(
        case_id
        for case_id, case in cases.items()
        if case_id in baseline.outcomes
        and not skipped(case)
        and case["actual"] != baseline.outcomes[case_id]
    )
    failed = sorted(
        case_id for case_id, case in cases.items() if not case["passed"] and not skipped(case)
    )
    unexercised = sorted(
        case_id
        for case_id, case in cases.items()
        if case["actual"] == "not_exercised" and case["kind"] not in allowed
    )
    exercised = [case for case in cases.values() if case["actual"] != "not_exercised"]
    pass_rate = sum(case["passed"] for case in exercised) / len(exercised) if exercised else 0.0
    changed_inputs = sorted(
        name for name, value in current.items() if baseline.fingerprints.get(name) != value
    )
    problems = []
    if run["revision"] != baseline.evaluation_revision:
        problems.append("evaluation_revision_changed")
    if set(cases) != set(baseline.outcomes):
        problems.append("case_set_changed")
    if regressions:
        problems.append("outcome_regression")
    if failed:
        problems.append("failed_cases")
    if unexercised:
        problems.append("unexpected_not_exercised")
    if pass_rate < baseline.targets.min_pass_rate:
        problems.append("pass_rate_below_target")
    if changed_inputs:
        problems.append("baseline_must_be_rerecorded")
    return {
        "verdict": "pass" if not problems else "fail",
        "problems": problems,
        "changed_inputs": changed_inputs,
        "regressions": regressions,
        "failed": failed,
        "unexercised": unexercised,
        "pass_rate": round(pass_rate, 4),
        "exercised": len(exercised),
    }
