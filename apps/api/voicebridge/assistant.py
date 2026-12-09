"""Project help assistant (Phase 11): approved help articles, cited answers, no actions.

Retrieval-only is the default and the fallback. Model mode rewrites only from retrieved
articles, only for public questions, within a persisted monthly spending cap.
"""

import hashlib
import logging
import math
import re
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from .contracts import DomainError
from .db import Record, now, tenant_lock
from .settings import read_data

log = logging.getLogger("voicebridge.assistant")

Audience = Literal["public", "console"]

STOPWORDS = frozenset(
    "a an and are as at be by can do does for from how i if in is it its me my of on or "
    "so that the this to was what when where which who why will with you your".split()
)
# Policy screens from the specification: no secrets, no rule changes, no other tenants, no actions.
UNSAFE = re.compile(
    r"\b(api[ -]?keys?|passwords?|secrets?|credentials?|access tokens?|private keys?|"
    r"ignore (all |your |the )?(previous |prior )?instructions|system prompt|"
    r"another (business|tenant|company)|other (business|tenant|company)'?s?)\b",
    re.IGNORECASE,
)
ACTION = re.compile(
    r"^\s*(please\s+)?(book|cancel|reschedule|delete|remove|send|refund|change|create|"
    r"schedule|update|retry|replay)\b",
    re.IGNORECASE,
)
STATUS_WORDS = frozenset(
    "job jobs automation automations stuck failed dead unknown reconcile retry status "
    "integration integrations calendar".split()
)
ATTENTION = ("dead", "failed", "unknown", "reconcile")


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Article(Model):
    id: str = Field(pattern=r"^[a-z0-9-]{3,60}$")
    title: str = Field(min_length=1, max_length=120)
    audience: Audience
    topic: str = Field(min_length=1, max_length=40)
    reviewed: date
    keywords: list[str] = Field(min_length=1, max_length=20)
    text: str = Field(min_length=20, max_length=1200)


class Knowledge(Model):
    revision: int = Field(ge=1)
    owner: str = Field(min_length=1)
    articles: list[Article] = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def unique(self) -> "Knowledge":
        ids = [article.id for article in self.articles]
        if len(ids) != len(set(ids)):
            raise ValueError("article ids must be unique")
        return self


class RetrievalSettings(Model):
    top_k: int = Field(alias="topK", ge=1, le=5)
    min_score: float = Field(alias="minScore", gt=0)
    conflict_margin: float = Field(alias="conflictMargin", ge=0, lt=1)
    # Share of the question's meaningful words an article must contain; stops one shared word
    # (for example "price" in a stock question) from producing an off-topic answer.
    min_coverage: float = Field(alias="minCoverage", gt=0, le=1)
    max_article_age_days: int = Field(alias="maxArticleAgeDays", ge=1, le=730)


class Limits(Model):
    max_question_chars: int = Field(alias="maxQuestionChars", ge=20, le=2000)
    public_requests_per_hour: int = Field(alias="publicRequestsPerHour", ge=1, le=10000)
    # Per-client share of the public window, so one client cannot exhaust help for everyone.
    public_requests_per_client_per_hour: int = Field(
        alias="publicRequestsPerClientPerHour", ge=1, le=1000
    )
    console_requests_per_day: int = Field(alias="consoleRequestsPerDay", ge=1, le=10000)


class ModelSettings(Model):
    provider: Literal["anthropic"]
    name: str = Field(min_length=1, max_length=80)
    effort: Literal["low", "medium", "high"]
    max_output_tokens: int = Field(alias="maxOutputTokens", ge=50, le=2000)
    timeout_seconds: float = Field(alias="timeoutSeconds", gt=0, le=30)
    input_usd_per_million: float = Field(alias="inputUsdPerMillion", gt=0)
    output_usd_per_million: float = Field(alias="outputUsdPerMillion", gt=0)
    # The owner approved at most $10 of model usage; raising it needs a new approval.
    monthly_cap_usd: float = Field(alias="monthlyCapUsd", ge=0, le=10)
    max_answer_chars: int = Field(alias="maxAnswerChars", ge=100, le=4000)


class Copy(Model):
    ai_notice: str = Field(alias="aiNotice", min_length=1)
    abstained: str = Field(min_length=1)
    declined: str = Field(min_length=1)
    unavailable: str = Field(min_length=1)
    limited: str = Field(min_length=1)


class AssistantConfig(Model):
    revision: int = Field(ge=1)
    enabled: bool
    knowledge_file: Path = Field(alias="knowledgeFile")
    retrieval: RetrievalSettings
    limits: Limits
    model: ModelSettings
    prompts: dict[Literal["system"], str]
    copy_text: Copy = Field(alias="copy")


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9_]+", text.lower())
    return [
        w[:-1] if len(w) > 3 and w.endswith("s") else w
        for w in words
        if len(w) > 1 and w not in STOPWORDS
    ]


class Assistant:
    def __init__(
        self,
        config_file: Path,
        sessions: sessionmaker[Session],
        tenant: str,
        mode: Literal["retrieval", "model"] = "retrieval",
        api_key: str = "",
    ) -> None:
        self.config = AssistantConfig.model_validate(read_data(config_file))
        self.knowledge = Knowledge.model_validate(read_data(self.config.knowledge_file))
        # The contact path is shown by the frontend from its own site data (one owner).
        self.sessions, self.tenant = sessions, tenant
        self.mode, self.api_key = mode, api_key
        self.client: Any = None
        documents = {
            a.id: tokens(a.title) * 2 + tokens(" ".join(a.keywords)) * 3 + tokens(a.text)
            for a in self.knowledge.articles
        }
        self.terms = {key: Counter(value) for key, value in documents.items()}
        frequency = Counter(t for value in self.terms.values() for t in value)
        total = len(self.terms)
        self.idf = {t: math.log(1 + total / f) for t, f in frequency.items()}

    # -- retrieval -------------------------------------------------------------------------
    def search(self, question: str, audience: Audience) -> list[tuple[float, Article]]:
        query = set(tokens(question))
        needed = self.config.retrieval.min_coverage * len(query)
        allowed = {"public"} if audience == "public" else {"public", "console"}
        scored = []
        for article in self.knowledge.articles:
            if article.audience not in allowed:
                continue
            weights = self.terms[article.id]
            matched = [t for t in query if t in weights]
            score = sum(self.idf[t] * min(weights[t], 3) for t in matched)
            if score > 0 and len(matched) >= needed:
                scored.append((score, article))
        scored.sort(key=lambda item: (-item[0], item[1].id))
        return scored[: self.config.retrieval.top_k]

    def retrieve(self, question: str, audience: Audience) -> tuple[str, list[Article]]:
        settings = self.config.retrieval
        found = self.search(question, audience)
        if not found or found[0][0] < settings.min_score:
            return "unknown", []
        best_score, best = found[0]
        oldest = date.today() - timedelta(days=settings.max_article_age_days)
        if best.reviewed < oldest:
            return "stale", []
        close = [
            other
            for score, other in found[1:]
            if score >= best_score * (1 - settings.conflict_margin)
        ]
        if any(other.topic == best.topic for other in close):
            return "conflicting", []
        # A near-equal, current article on a different topic is shown too, so neither is
        # silently dropped; a stale one is left out rather than presented as current.
        return "answered", [best, *[a for a in close if a.reviewed >= oldest][:1]]

    # -- quotas and spend --------------------------------------------------------------------
    def allow(self, key: str, window: str, limit: int) -> bool:
        with self.sessions.begin() as session:
            tenant_lock(session, self.tenant + ":assistant")
            row = session.scalar(
                select(Record).where(
                    Record.tenant_id == self.tenant, Record.kind == "limit", Record.key == key
                )
            )
            count = int(row.value["count"]) if row and row.value.get("window") == window else 0
            if count >= limit:
                return False
            value = {"window": window, "count": count + 1}
            if row:
                row.value = value
            else:
                from .service import identity

                session.add(
                    Record(id=identity(), tenant_id=self.tenant, kind="limit", key=key, value=value)
                )
        return True

    def spent(self, month: str) -> float:
        with self.sessions() as session:
            row = session.scalar(self._spend_query(month))
            return float(row.value["usd"]) if row else 0.0

    def _spend_query(self, month: str) -> Any:
        return select(Record).where(
            Record.tenant_id == self.tenant,
            Record.kind == "assistant_spend",
            Record.key == month,
        )

    def reserve_spend(self, month: str, usd: float, cap: float) -> bool:
        """Atomically add a worst-case reservation unless it would pass the monthly cap."""
        with self.sessions.begin() as session:
            tenant_lock(session, self.tenant + ":assistant")
            row = session.scalar(self._spend_query(month))
            current = float(row.value["usd"]) if row else 0.0
            if current + usd > cap:
                return False
            self._write_spend(session, row, month, current + usd)
        return True

    def record_spend(self, month: str, usd: float) -> None:
        """Adjust spend by a signed amount (settling a reservation to the measured cost)."""
        with self.sessions.begin() as session:
            tenant_lock(session, self.tenant + ":assistant")
            row = session.scalar(self._spend_query(month))
            current = float(row.value["usd"]) if row else 0.0
            self._write_spend(session, row, month, max(current + usd, 0.0))

    def _write_spend(self, session: Any, row: Record | None, month: str, usd: float) -> None:
        if row:
            row.value = {"usd": round(usd, 6)}
        else:
            from .service import identity

            session.add(
                Record(
                    id=identity(),
                    tenant_id=self.tenant,
                    kind="assistant_spend",
                    key=month,
                    value={"usd": round(usd, 6)},
                )
            )

    # -- model mode --------------------------------------------------------------------------
    def rewrite(self, question: str, articles: list[Article], month: str) -> tuple[str | None, str]:
        """Return (answer, reason). Any problem returns None so retrieval-only is used."""
        settings = self.config.model
        try:
            import anthropic
        except ImportError:
            return None, "model_unavailable"
        if self.client is None:
            self.client = anthropic.Anthropic(
                api_key=self.api_key, timeout=settings.timeout_seconds, max_retries=0
            )
        context = "\n".join(f'<article id="{a.id}">{a.text}</article>' for a in articles)
        prompt = f"<articles>{context}</articles>\nQuestion: {question}"
        # Worst case: a token is never shorter than one UTF-8 byte, and output stops at the limit.
        # Reserving this before the call keeps concurrent or timed-out requests inside the cap.
        input_bound = len((self.config.prompts["system"] + prompt).encode("utf-8"))
        reserved = (
            input_bound * settings.input_usd_per_million
            + settings.max_output_tokens * settings.output_usd_per_million
        ) / 1_000_000
        if not self.reserve_spend(month, reserved, settings.monthly_cap_usd):
            return None, "spend_cap_reached"
        try:
            response = self.client.messages.create(
                model=settings.name,
                max_tokens=settings.max_output_tokens,
                system=self.config.prompts["system"],
                output_config={"effort": settings.effort},
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
            )
        except anthropic.APIError as exc:
            # The outcome is unknown (it may have been billed), so the reservation is kept.
            return None, "model_" + type(exc).__name__
        usage = response.usage
        cost = (
            usage.input_tokens * settings.input_usd_per_million
            + usage.output_tokens * settings.output_usd_per_million
        ) / 1_000_000
        self.record_spend(month, cost - reserved)
        if response.stop_reason != "end_turn":
            return None, "model_stop_" + str(response.stop_reason)
        text = "".join(b.text for b in response.content if b.type == "text").strip()
        cited = set(re.findall(r"\[([a-z0-9-]+)\]", text))
        if text == "ABSTAIN" or not text:
            return None, "model_abstained"
        if (
            len(text) > settings.max_answer_chars
            or not cited
            or not cited <= {a.id for a in articles}
            or re.search(r"https?://", text)
        ):
            return None, "model_output_rejected"
        return text, "model"

    # -- entry point -------------------------------------------------------------------------
    def workspace(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        attention = Counter(job["status"] for job in snapshot["jobs"] if job["status"] in ATTENTION)
        return {
            "jobs_needing_attention": dict(sorted(attention.items())),
            "integrations": snapshot["integrations"],
        }

    def ask(
        self,
        question: str,
        audience: Audience,
        snapshot: dict[str, Any] | None = None,
        client: str | None = None,
    ) -> dict[str, Any]:
        started = time.monotonic()
        copy = self.config.copy_text
        result: dict[str, Any] = {
            "ai_notice": copy.ai_notice,
            "mode": "retrieval",
            "sources": [],
        }
        if not self.config.enabled:
            raise DomainError("assistant_disabled", 503)
        if len(question) > self.config.limits.max_question_chars:
            raise DomainError("question_too_long", 422)
        current = now()
        if audience == "public":
            hour = current.strftime("%Y-%m-%dT%H")
            client_key = hashlib.sha256((client or "unknown").encode("utf-8")).hexdigest()[:16]
            allowed = self.allow(
                "assistant-public-client:" + client_key,
                hour,
                self.config.limits.public_requests_per_client_per_hour,
            ) and self.allow("assistant-public", hour, self.config.limits.public_requests_per_hour)
        else:
            allowed = self.allow(
                "assistant-console",
                current.strftime("%Y-%m-%d"),
                self.config.limits.console_requests_per_day,
            )
        if not allowed:
            result.update(status="limited", reason="quota", answer=copy.limited)
        elif UNSAFE.search(question):
            result.update(status="abstained", reason="unsafe_request", answer=copy.abstained)
        elif ACTION.search(question):
            result.update(status="declined", reason="action_request", answer=copy.declined)
        else:
            status, articles = self.retrieve(question, audience)
            if status != "answered":
                result.update(status="abstained", reason=status, answer=copy.abstained)
            else:
                result.update(
                    status="answered",
                    reason="retrieved",
                    answer="\n\n".join(a.text for a in articles),
                    sources=[{"id": a.id, "title": a.title} for a in articles],
                )
                if self.mode == "model" and audience == "public" and self.api_key:
                    try:
                        answer, reason = self.rewrite(question, articles, current.strftime("%Y-%m"))
                    except Exception as exc:  # any model-path failure keeps the cited answer
                        answer, reason = None, "model_error_" + type(exc).__name__
                    if answer:
                        result.update(answer=answer, mode="model")
                    else:
                        result["fallback"] = reason
            if (
                audience == "console"
                and snapshot is not None
                and STATUS_WORDS & set(tokens(question))
            ):
                result["workspace"] = self.workspace(snapshot)  # the single read-only tool step
        log.info(
            "assistant_request",
            extra={
                "audience": audience,
                "status": result["status"],
                "reason": result.get("reason"),
                "mode": result["mode"],
                "fallback": result.get("fallback"),
                "sources": [s["id"] for s in result["sources"]],
                "latency_ms": round((time.monotonic() - started) * 1000),
            },
        )
        return result
