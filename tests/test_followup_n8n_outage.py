"""P6.2: an n8n outage before any byte is sent retries; a mid-request cut stays ambiguous."""

from datetime import timedelta
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from voicebridge.connectors import RetryableFailure, UnknownOutcome
from voicebridge.db import Job, now

from .test_booking_engine import request


def expect(condition: bool, message: str) -> None:
    if not condition:
        pytest.fail(message)


def use_n8n(app: FastAPI) -> Any:
    worker = app.state.worker
    worker.delivery.settings = worker.delivery.settings.model_copy(
        update={"followup_transport": "n8n"}
    )
    return worker


def followup(app: FastAPI, booking: str) -> dict[str, Any]:
    jobs = app.state.service.snapshot("northline")["jobs"]
    return next(j for j in jobs if j["kind"] == "followup" and j["booking_id"] == booking)


@pytest.mark.parametrize(
    ("failure", "expected"),
    [
        (httpx.ConnectError("refused"), RetryableFailure),
        (httpx.ConnectTimeout("no connection"), RetryableFailure),
        (httpx.ReadTimeout("sent, no answer"), UnknownOutcome),
        (httpx.RemoteProtocolError("connection cut"), UnknownOutcome),
    ],
)
def test_only_pre_send_failures_are_retryable(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch, failure: Exception, expected: type
) -> None:
    worker = use_n8n(app)

    def fail(*args: Any, **kwargs: Any) -> httpx.Response:
        raise failure

    booking = app.state.service.book("northline", request(app, "n8n-" + type(failure).__name__))
    app.state.providers.drain_calendar("northline", booking["booking_id"])
    with app.state.service.sessions() as session:
        row = session.get(Job, followup(app, booking["booking_id"])["id"])
        operation, payload = row.operation_key, row.payload
    monkeypatch.setattr(httpx.Client, "post", fail)
    with pytest.raises(expected):
        worker.delivery.followup(operation, payload)


def test_n8n_down_then_restarted_delivers_without_losing_the_job(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    booking = app.state.service.book("northline", request(app, "n8n-outage"))["booking_id"]
    app.state.providers.drain_calendar("northline", booking)
    worker = use_n8n(app)
    sent: list[dict[str, Any]] = []
    state = {"up": False}

    def n8n(client: Any, url: str, **kwargs: Any) -> httpx.Response:
        if not state["up"]:
            raise httpx.ConnectError("n8n stopped")
        sent.append(kwargs["json"])
        body = {"operation_key": kwargs["json"]["operation_key"], "accepted": True}
        return httpx.Response(200, json={**body, "receipt": "test-receipt"})

    monkeypatch.setattr(httpx.Client, "post", n8n)
    job_id = followup(app, booking)["id"]
    worker.run_one(job_id)
    waiting = followup(app, booking)
    expect(waiting["status"] == "failed", f"outage must keep the job for retry: {waiting}")
    expect(waiting["detail"] == "known_pre_send_failure", f"reason must be visible: {waiting}")
    expect(not sent, "nothing may be sent while n8n is down")

    state["up"] = True
    with app.state.service.sessions.begin() as session:
        session.get(Job, job_id).next_run = now() - timedelta(seconds=1)  # backoff elapsed
    worker.run_one(job_id)
    delivered = followup(app, booking)
    expect(delivered["status"] == "completed", f"restart must deliver: {delivered}")
    expect(delivered["receipt"] == "test-receipt", f"receipt must be kept: {delivered}")
    expect(len(sent) == 1, f"exactly one delivery expected, got {len(sent)}")
