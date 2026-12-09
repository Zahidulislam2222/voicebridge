"""P5.5: revoked OAuth and missing scopes stay visible and recover through an audited replay."""

import secrets
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from voicebridge.connectors import GoogleCalendar

from .test_booking_engine import request
from .test_http_providers_knowledge import headers


def expect(condition: bool, message: str) -> None:
    if not condition:
        pytest.fail(message)


def job(app: FastAPI, booking_id: str, kind: str) -> dict[str, Any]:
    jobs = app.state.service.snapshot("northline")["jobs"]
    return next(j for j in jobs if j["kind"] == kind and j["booking_id"] == booking_id)


def audit_actions(app: FastAPI) -> list[str]:
    return [row["action"] for row in app.state.service.snapshot("northline")["audit"]]


def google(app: FastAPI) -> GoogleCalendar:
    settings = app.state.service.settings
    calendar = GoogleCalendar(
        settings.model_copy(
            update={"provider": settings.provider.model_copy(update={"calendar_enabled": True})}
        ),
        app.state.service.business.timezone,
    )
    app.state.service.calendar = calendar
    return calendar


class FakeGoogle:
    """Token endpoint and approved calendar with a switchable failure mode."""

    def __init__(self) -> None:
        self.mode = "revoked"
        self.events: dict[str, dict[str, Any]] = {}

    def token(self, *args: Any, **kwargs: Any) -> httpx.Response:
        if self.mode == "revoked":
            return httpx.Response(400, json={"error": "invalid_grant"})
        # A random per-run value: the fake issuer never returns a fixed credential.
        return httpx.Response(200, json={"access_token": secrets.token_urlsafe(16)})

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        if self.mode == "missing_scope":
            return httpx.Response(403, json={"error": {"code": 403}})
        path = httpx.URL(url).path
        key = path.rsplit("/", 1)[-1]
        if method == "GET" and ("?" in url or path.endswith("/events")):
            return httpx.Response(200, json={"items": []})
        if method == "GET":
            event = self.events.get(key)
            return httpx.Response(200, json=event) if event else httpx.Response(404)
        body = kwargs["json"]
        self.events[body["id"]] = {**body, "status": "confirmed", "etag": "test-etag"}
        return httpx.Response(200, json=self.events[body["id"]])


@pytest.mark.parametrize(
    ("mode", "code"),
    [
        ("revoked", "oauth_revoked_or_scope_missing"),
        ("missing_scope", "connector_authorization_denied"),
    ],
)
def test_calendar_authorization_failure_is_visible_and_replay_recovers(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch, mode: str, code: str
) -> None:
    booking = app.state.service.book("northline", request(app, "auth-" + mode))["booking_id"]
    fake = FakeGoogle()
    fake.mode = mode
    monkeypatch.setattr(httpx.Client, "post", lambda client, *a, **k: fake.token(*a, **k))
    monkeypatch.setattr(
        httpx.Client, "request", lambda client, method, url, **k: fake.request(method, url, **k)
    )
    google(app)
    calendar_job = job(app, booking, "calendar")
    app.state.worker.run_one(calendar_job["id"])
    failed = job(app, booking, "calendar")
    expect(failed["status"] == "dead", f"authorization failure must stop retries: {failed}")
    expect(failed["detail"] == code, f"the operator must see why it stopped: {failed}")
    expect(not fake.events, "no event may be written without authorization")

    fake.mode = "authorized"  # The owner re-consents; the job does not retry by itself.
    with TestClient(app) as client:
        replay = client.post(f"/api/jobs/{calendar_job['id']}/replay", headers=headers(app))
    expect(replay.status_code == 204, f"replay refused: {replay.status_code}")
    app.state.worker.run_one(calendar_job["id"])
    recovered = job(app, booking, "calendar")
    expect(recovered["status"] == "completed", f"replay must complete: {recovered}")
    expect(booking in fake.events, "the recovered write must reach the calendar")
    expect("job.replayed" in audit_actions(app), "replay must leave an audit entry")


def test_crm_revoked_or_unscoped_token_is_visible_and_replay_recovers(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    booking = app.state.service.book("northline", request(app, "auth-crm"))["booking_id"]
    app.state.providers.drain_calendar("northline", booking)
    worker = app.state.worker
    worker.delivery.settings = worker.delivery.settings.model_copy(
        update={
            "provider": worker.delivery.settings.provider.model_copy(update={"crm_enabled": True})
        }
    )
    state = {"status": 401}
    contact = request(app)

    def hubspot(client: Any, method: str, url: str, **kwargs: Any) -> httpx.Response:
        if state["status"] != 200:
            return httpx.Response(state["status"])
        if url.endswith("/search"):
            return httpx.Response(200, json={"results": []})
        properties = {"email": contact.email, "firstname": contact.name, "phone": contact.phone}
        return httpx.Response(200, json={"id": "test-contact", "properties": properties})

    monkeypatch.setattr(httpx.Client, "request", hubspot)
    crm_job = job(app, booking, "crm")
    for status in (401, 403):  # Revoked token, then a token missing the contacts scope.
        state["status"] = status
        worker.run_one(crm_job["id"])
        failed = job(app, booking, "crm")
        expect(failed["status"] == "dead", f"HTTP {status} must stop retries: {failed}")
        expect(failed["detail"] == "connector_authorization_denied", f"{status}: {failed}")
        if status == 401:
            with TestClient(app) as client:
                client.post(f"/api/jobs/{crm_job['id']}/replay", headers=headers(app))

    state["status"] = 200
    with TestClient(app) as client:
        replay = client.post(f"/api/jobs/{crm_job['id']}/replay", headers=headers(app))
    expect(replay.status_code == 204, f"replay refused: {replay.status_code}")
    worker.run_one(crm_job["id"])
    recovered = job(app, booking, "crm")
    expect(recovered["status"] == "completed", f"replay must complete: {recovered}")
    expect(recovered["receipt"] == "test-contact", f"receipt must match: {recovered}")
    expect(audit_actions(app).count("job.replayed") >= 2, "each replay must be audited")
