import json
from pathlib import Path

import pytest
from pydantic import ValidationError
from voicebridge.objectives import ServiceObjectives, load_objectives
from voicebridge.settings import Settings

OBJECTIVES = Path("config/service-objectives.json")


def expect(condition: bool, message: str) -> None:
    """Explicit check that survives optimized Python, unlike a bare assert."""
    if not condition:
        pytest.fail(message)


def raw() -> dict:
    return json.loads(OBJECTIVES.read_text(encoding="utf-8"))


def test_owner_confirmed_objectives_validate() -> None:
    objectives = load_objectives(OBJECTIVES)
    expect(objectives.confirmed_by == "owner", "objectives must be owner-confirmed")
    ids = {i.id for i in objectives.indicators}
    expect(
        {"dashboard_api_availability", "booking_operation_success"} <= ids,
        "core indicators missing",
    )
    expect(
        all(i.target_percent == 99.5 for i in objectives.indicators),
        "stage A/B objective is 99.5%",
    )
    expect(objectives.recovery.rpo_hours == 24, "RPO is 24 hours")
    expect(objectives.recovery.rto_hours == 4, "RTO is 4 hours")
    expect(
        objectives.timeout_budgets.voice_tool_provider_attempts == 1,
        "voice tools never retry provider writes",
    )


def test_worker_settings_fit_the_declared_retry_budget() -> None:
    objectives = load_objectives(OBJECTIVES)
    fields = Settings.model_fields
    expect("max_attempts" in fields and "backoff_seconds" in fields, "worker retry settings exist")
    expect(objectives.timeout_budgets.worker_max_attempts <= 20, "worker attempts are bounded")


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("timeoutBudgets", "voiceToolProviderAttempts"), 2),
        (("recovery", "backupFrequencyHours"), 48),
        (("indicators", 0, "targetPercent"), 100),
        (("confirmedBy",), "agent"),
    ],
)
def test_unsafe_objective_changes_are_rejected(path: tuple, value: object) -> None:
    data = raw()
    target = data
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    with pytest.raises(ValidationError):
        ServiceObjectives.model_validate(data)


def test_duplicate_and_unknown_fields_are_rejected() -> None:
    data = raw()
    data["indicators"].append(dict(data["indicators"][0]))
    with pytest.raises(ValidationError):
        ServiceObjectives.model_validate(data)
    data = raw()
    data["uptimeAchieved"] = 100
    with pytest.raises(ValidationError):
        ServiceObjectives.model_validate(data)
