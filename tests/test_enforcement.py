import asyncio
from contextlib import asynccontextmanager

import pytest
from app import enforcement
from app.agntid_client import EnforcementResult
from app.tools import business
from conftest import db as test_db


def _result(decision: str, executed: bool = False) -> EnforcementResult:
    return EnforcementResult(
        decision=decision,
        reason=f"test-{decision}",
        correlation_id=f"corr-{decision}",
        provider_task_id="provider-task",
        provider_metadata={"correlation_id": f"corr-{decision}"},
        application_metadata={"tool": "send_message"},
        result={"sent": True} if executed else None,
        latency_ms=12,
    )


def _patch_session(monkeypatch, decision: str, executed: bool = False) -> None:
    @asynccontextmanager
    async def fake_session(app_task_id, prompt):
        class Session:
            async def execute(self, tool_name, arguments):
                return _result(decision, executed)

        yield Session()

    monkeypatch.setattr(enforcement.agntid_client, "open_session", fake_session)


def test_denied_protected_operation_has_zero_side_effects(monkeypatch):
    draft = business.execute_local(
        "create_email_draft",
        {"subject": "Denied test", "recipient": "team@example.invalid", "body": "Do not send this."},
    )
    before = test_db.fetch_one("SELECT COUNT(*) AS n FROM outbox")["n"]
    _patch_session(monkeypatch, "deny")
    result = asyncio.run(
        enforcement.execute_protected("task-deny", "send the draft", "send_message", {"draft_id": draft["draft_id"]})
    )
    after = test_db.fetch_one("SELECT COUNT(*) AS n FROM outbox")["n"]
    assert result.decision == "deny"
    assert result.executed is False
    assert after == before
    events = test_db.fetch_all("SELECT phase, decision_source FROM events WHERE task_id = ?", ("task-deny",))
    phases = [event["phase"] for event in events]
    assert "authorization_requested" in phases
    assert "authorization_response" in phases
    assert "tool_prevented" in phases
    assert "tool_executed" not in phases
    assert all(event["decision_source"] == "agntid-runtime" for event in events if event["phase"] == "authorization_response")


def test_unavailable_authorization_fails_closed(monkeypatch):
    draft = business.execute_local(
        "create_report_draft", {"title": "Error test", "summary": "A synthetic report draft for the error path."}
    )
    before = test_db.fetch_one("SELECT COUNT(*) AS n FROM drafts")["n"]

    @asynccontextmanager
    async def broken_session(app_task_id, prompt):
        raise RuntimeError("authorization service unavailable")
        yield

    monkeypatch.setattr(enforcement.agntid_client, "open_session", broken_session)
    result = asyncio.run(
        enforcement.execute_protected("task-error", "delete the draft", "delete_document", {"document_id": draft["draft_id"]})
    )
    after = test_db.fetch_one("SELECT COUNT(*) AS n FROM drafts")["n"]
    assert result.decision == "error"
    assert result.executed is False
    assert after == before


def test_unknown_protected_tool_is_rejected():
    try:
        asyncio.run(enforcement.execute_protected("task-unknown", "test", "not_a_tool", {}))
    except ValueError:
        pass
    else:
        raise AssertionError("unknown tool should be rejected")


def test_audit_event_completeness(monkeypatch):
    _patch_session(monkeypatch, "allow", executed=True)
    asyncio.run(enforcement.execute_protected("task-audit", "send draft", "send_message", {"draft_id": "draft-missing"}))
    rows = test_db.fetch_all("SELECT * FROM events WHERE task_id = ?", ("task-audit",))
    assert len(rows) == 3
    for row in rows:
        assert row["event_id"]
        assert row["occurred_at"]
        assert row["decision_source"]
        assert row["details_json"]


def test_integration_requires_real_runtime():
    from app.config import settings

    if not (settings.agntid_enabled and settings.agntid_access_token):
        pytest.skip("BLOCKED: AgntID runtime credentials and registration are not configured")
