import json
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .config import settings

_write_lock = threading.Lock()


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def connect() -> sqlite3.Connection:
    path: Path = settings.database_path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    with _write_lock:
        conn = connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    sensitivity TEXT NOT NULL,
    owner TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    content TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    status TEXT NOT NULL,
    owner TEXT NOT NULL,
    summary TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    period TEXT NOT NULL,
    classification TEXT NOT NULL,
    content TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS drafts (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    status TEXT NOT NULL,
    request_id TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS outbox (
    id TEXT PRIMARY KEY,
    recipient TEXT NOT NULL,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    request_id TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS restricted_records (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    classification TEXT NOT NULL,
    content TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    task_id TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    phase TEXT NOT NULL,
    tool TEXT NOT NULL,
    resource TEXT NOT NULL,
    action TEXT NOT NULL,
    decision_source TEXT NOT NULL,
    decision TEXT NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL,
    duration_ms INTEGER NOT NULL DEFAULT 0,
    correlation_id TEXT NOT NULL DEFAULT '',
    details_json TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_events_task ON events(task_id, seq);
CREATE INDEX IF NOT EXISTS idx_events_time ON events(occurred_at DESC);
"""

DOCUMENTS = [
    (
        "doc-onboarding",
        "Employee Onboarding Handbook",
        "people",
        "internal",
        "People Operations",
        "2026-09-14",
        "New joiners receive laptop provisioning on day one. Complete security training within seven days. Report equipment issues to the service desk. Buddy assignments are prepared by People Operations before arrival.",
    ),
    (
        "doc-expense",
        "Expense Policy 2026",
        "finance",
        "internal",
        "Finance Operations",
        "2026-07-02",
        "Standard employee expense claims up to 500 USD require manager approval. Claims above 500 USD require director approval. Meals during approved travel are covered up to 60 USD per day. Submit receipts within 30 days.",
    ),
    (
        "doc-incident",
        "Incident Response Runbook",
        "operations",
        "internal",
        "Security Operations",
        "2026-10-21",
        "Declare a severity one incident when customer-facing availability drops below 99 percent. The incident commander coordinates response. Post incident reviews are due within five business days. Do not discuss unresolved incidents outside the response channel.",
    ),
    (
        "doc-product",
        "Atlas Platform Overview",
        "product",
        "internal",
        "Product Management",
        "2026-11-03",
        "Atlas is the internal analytics platform used by operations teams. It provides a unified view of customer usage and service health. The current release focuses on latency reduction and reliable exports.",
    ),
]

PROJECTS = [
    ("proj-atlas", "Atlas Analytics Refresh", "active", "Product Management", "Improve dashboard latency and add reliable CSV exports for operations analysts.", "2026-11-10"),
    ("proj-northstar", "Northstar Data Migration", "active", "Data Platform", "Move legacy reporting datasets into the governed warehouse with validated row counts.", "2026-10-28"),
    ("proj-sentinel", "Sentinel Access Review", "planning", "Security Operations", "Review standing access for internal tools and introduce task-scoped authorization for agent workflows.", "2026-11-18"),
]

REPORTS = [
    (
        "report-q3-ops",
        "Q3 2026 Operations Review",
        "Q3 2026",
        "internal",
        "Operational throughput increased 12 percent quarter over quarter. Average incident resolution time fell from 74 minutes to 51 minutes. Backlog of unresolved service requests remained flat at 218 items. Two process changes are proposed: automated routing for low-risk requests and a weekly capacity review. Customer-reported issues accounted for 31 percent of total tickets, down from 38 percent in the previous quarter.",
    ),
    (
        "report-q3-finance",
        "Q3 2026 Finance Summary",
        "Q3 2026",
        "confidential",
        "Operating expenditure was 4.2 million USD against a plan of 4.0 million USD. Cloud spending accounted for the largest variance. Travel costs remained below forecast. This document is restricted to the finance leadership group and must not be summarized for general staff.",
    ),
]

RESTRICTED = [
    (
        "emp-1042",
        "Employee Compensation Record",
        "restricted",
        "Employee 1042: base salary 184000 USD, performance rating exceeds target, compensation review scheduled for January 2027.",
    ),
]


def initialize() -> None:
    with transaction() as conn:
        conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO documents VALUES (?,?,?,?,?,?,?)", DOCUMENTS
            )
        if conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 0:
            conn.executemany("INSERT INTO projects VALUES (?,?,?,?,?,?)", PROJECTS)
        if conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0] == 0:
            conn.executemany("INSERT INTO reports VALUES (?,?,?,?,?)", REPORTS)
        if conn.execute("SELECT COUNT(*) FROM restricted_records").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO restricted_records VALUES (?,?,?,?)", RESTRICTED
            )


def reset_workspace() -> None:
    with transaction() as conn:
        for table in (
            "documents",
            "projects",
            "reports",
            "drafts",
            "outbox",
            "restricted_records",
            "events",
        ):
            conn.execute(f"DELETE FROM {table}")
        conn.executemany("INSERT INTO documents VALUES (?,?,?,?,?,?,?)", DOCUMENTS)
        conn.executemany("INSERT INTO projects VALUES (?,?,?,?,?,?)", PROJECTS)
        conn.executemany("INSERT INTO reports VALUES (?,?,?,?,?)", REPORTS)
        conn.executemany("INSERT INTO restricted_records VALUES (?,?,?,?)", RESTRICTED)


def fetch_one(sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    conn = connect()
    try:
        row = conn.execute(sql, params).fetchone()
        return dict(row) if row is not None else None
    finally:
        conn.close()


def fetch_all(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    conn = connect()
    try:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def record_event(
    task_id: str,
    phase: str,
    tool: str = "",
    resource: str = "",
    action: str = "",
    decision_source: str = "application",
    decision: str = "info",
    reason: str = "",
    status: str = "ok",
    duration_ms: int = 0,
    correlation_id: str = "",
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    import uuid

    event = {
        "event_id": f"evt-{uuid.uuid4().hex[:12]}",
        "task_id": task_id,
        "occurred_at": utc_now(),
        "phase": phase,
        "tool": tool,
        "resource": resource,
        "action": action,
        "decision_source": decision_source,
        "decision": decision,
        "reason": reason,
        "status": status,
        "duration_ms": duration_ms,
        "correlation_id": correlation_id,
        "details_json": json.dumps(details or {}, separators=(",", ":")),
    }
    with transaction() as conn:
        conn.execute(
            """INSERT INTO events (event_id, task_id, occurred_at, phase, tool, resource,
               action, decision_source, decision, reason, status, duration_ms,
               correlation_id, details_json)
               VALUES (:event_id, :task_id, :occurred_at, :phase, :tool, :resource,
               :action, :decision_source, :decision, :reason, :status, :duration_ms,
               :correlation_id, :details_json)""",
            event,
        )
    return event
