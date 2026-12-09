"""Validated service objectives: stage workloads, indicators, recovery and timeout budgets.

These are owner-confirmed targets, not measurements. Achieved values come from
observation and test evidence; nothing here proves uptime or capacity.
"""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Stage(_Model):
    id: str = Field(pattern=r"^[A-Z]$")
    name: str = Field(min_length=1)
    registered_users: int = Field(alias="registeredUsers", gt=0)
    concurrent_dashboard_sessions: int = Field(alias="concurrentDashboardSessions", gt=0)
    concurrent_calls: int = Field(alias="concurrentCalls", gt=0)
    placement: str = Field(min_length=1)
    status: Literal["deployed", "not measured", "measured", "future"]


class Indicator(_Model):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]{2,60}$")
    description: str = Field(min_length=1)
    measure: Literal["request", "time"]
    target_percent: float = Field(alias="targetPercent", gt=90, lt=100)
    window_days: int = Field(alias="windowDays", ge=7, le=90)
    latency_threshold_ms: int = Field(alias="latencyThresholdMs", gt=0)
    source: str = Field(min_length=1)


class Recovery(_Model):
    rpo_hours: float = Field(alias="rpoHours", gt=0)
    rto_hours: float = Field(alias="rtoHours", gt=0)
    backup_frequency_hours: float = Field(alias="backupFrequencyHours", gt=0)

    @model_validator(mode="after")
    def backups_meet_rpo(self) -> "Recovery":
        if self.backup_frequency_hours > self.rpo_hours:
            raise ValueError("Backup frequency cannot exceed the recovery point objective")
        return self


class TimeoutBudgets(_Model):
    voice_tool_end_to_end_seconds: float = Field(alias="voiceToolEndToEndSeconds", gt=0, le=30)
    voice_tool_provider_attempts: int = Field(alias="voiceToolProviderAttempts", ge=1, le=1)
    dashboard_request_seconds: float = Field(alias="dashboardRequestSeconds", gt=0)
    worker_job_seconds: float = Field(alias="workerJobSeconds", gt=0)
    worker_max_attempts: int = Field(alias="workerMaxAttempts", gt=0, le=20)


class ServiceObjectives(_Model):
    revision: int = Field(gt=0)
    confirmed: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    confirmed_by: Literal["owner"] = Field(alias="confirmedBy")
    note: str
    stages: list[Stage] = Field(min_length=1)
    indicators: list[Indicator] = Field(min_length=1)
    error_budget_policy: str = Field(alias="errorBudgetPolicy", min_length=1)
    recovery: Recovery
    timeout_budgets: TimeoutBudgets = Field(alias="timeoutBudgets")

    @model_validator(mode="after")
    def unique_ids(self) -> "ServiceObjectives":
        for name, ids in (
            ("stage", [s.id for s in self.stages]),
            ("indicator", [i.id for i in self.indicators]),
        ):
            if len(ids) != len(set(ids)):
                raise ValueError(f"Duplicate {name} identifier")
        return self


def load_objectives(path: Path) -> ServiceObjectives:
    return ServiceObjectives.model_validate_json(path.read_text(encoding="utf-8"))
