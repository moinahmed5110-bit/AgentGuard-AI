from __future__ import annotations

import csv
import io
import json
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

import agntid
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from . import agntid_client, db
from .config import settings
from .llm.provider import get_provider
from .models import (
    AuditEvent,
    DashboardResponse,
    HealthResponse,
    ScenarioRequest,
    TaskRequest,
    TaskResponse,
)
from .orchestrator import run_task
from .tools.registry import REGISTRY


@asynccontextmanager
async def lifespan(application: FastAPI):
    db.initialize()
    yield


app = FastAPI(title="AgentGuard AI API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="agentguard-api",
        version="0.1.0",
        agntid_sdk=agntid.__version__,
        timestamp=datetime.now(UTC),
    )


@app.get("/api/status")
async def status() -> dict[str, Any]:
    runtime = await agntid_client.check_status()
    provider = get_provider()
    return {
        "agntid": runtime.__dict__,
        "llm": {
            "provider": settings.llm_provider,
            "label": provider.label(),
            "configured": settings.llm_provider == "openai" and bool(settings.openai_api_key),
        },
        "environment": {
            "python_minimum": "3.13",
            "sdk_version": agntid.__version__,
            "workspace": "synthetic",
        },
    }


@app.get("/api/tools")
def tools() -> list[dict[str, Any]]:
    return [
        {
            "name": spec.name,
            "description": spec.description,
            "category": spec.category,
            "resource": spec.resource,
            "action": spec.action,
            "boundary": spec.boundary,
            "side_effect": spec.side_effect,
            "input_schema": spec.input_schema,
            "example_args": spec.example_args,
        }
        for spec in REGISTRY.values()
    ]


@app.post("/api/tasks", response_model=TaskResponse)
async def create_task(request: TaskRequest) -> TaskResponse:
    try:
        return await run_task(request.prompt)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)[:200]) from exc


@app.get("/api/tasks/{task_id}")
def get_task(task_id: str) -> dict[str, Any]:
    events = db.fetch_all(
        "SELECT * FROM events WHERE task_id = ? ORDER BY seq", (task_id,)
    )
    if not events:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"task_id": task_id, "events": [_event_dict(row) for row in events]}


def _event_dict(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "event_id": row["event_id"],
        "task_id": row["task_id"],
        "occurred_at": row["occurred_at"],
        "phase": row["phase"],
        "tool": row["tool"],
        "resource": row["resource"],
        "action": row["action"],
        "decision_source": row["decision_source"],
        "decision": row["decision"],
        "reason": row["reason"],
        "status": row["status"],
        "duration_ms": row["duration_ms"],
        "correlation_id": row["correlation_id"],
        "details": json.loads(row["details_json"]),
    }


@app.get("/api/dashboard", response_model=DashboardResponse)
async def dashboard() -> DashboardResponse:
    runtime = await agntid_client.check_status()
    rows = db.fetch_all("SELECT * FROM events ORDER BY seq DESC LIMIT 200")
    counts: dict[str, int] = {}
    for row in rows:
        if row["phase"] == "authorization_response":
            counts[row["decision"]] = counts.get(row["decision"], 0) + 1
    task_rows = db.fetch_all(
        "SELECT task_id, MIN(occurred_at) AS started, COUNT(*) AS events, "
        "SUM(CASE WHEN decision = 'deny' THEN 1 ELSE 0 END) AS denied "
        "FROM events WHERE phase IN ('user_request','task_completed') "
        "GROUP BY task_id ORDER BY started DESC LIMIT 8"
    )
    recent = [
        {
            "task_id": row["task_id"],
            "started": row["started"],
            "events": db.fetch_one(
                "SELECT COUNT(*) AS n FROM events WHERE task_id = ?", (row["task_id"],)
            )["n"],
            "denied": row["denied"] or 0,
        }
        for row in task_rows
    ]
    return DashboardResponse(
        status=runtime.__dict__,
        metrics={
            "evaluations": sum(counts.values()),
            "authorized": counts.get("allow", 0),
            "denied": counts.get("deny", 0),
            "errors": counts.get("error", 0),
            "tasks": db.fetch_one("SELECT COUNT(DISTINCT task_id) AS n FROM events")["n"],
        },
        decisions=[{"decision": key, "count": value} for key, value in sorted(counts.items())],
        recent_tasks=recent,
        tools=[
            {
                "name": spec.name,
                "category": spec.category,
                "boundary": spec.boundary,
                "action": spec.action,
            }
            for spec in REGISTRY.values()
        ],
        workspace={
            "documents": db.fetch_one("SELECT COUNT(*) AS n FROM documents")["n"],
            "projects": db.fetch_one("SELECT COUNT(*) AS n FROM projects")["n"],
            "reports": db.fetch_one("SELECT COUNT(*) AS n FROM reports")["n"],
            "drafts": db.fetch_one("SELECT COUNT(*) AS n FROM drafts")["n"],
            "outbox_messages": db.fetch_one("SELECT COUNT(*) AS n FROM outbox")["n"],
            "restricted_records": db.fetch_one("SELECT COUNT(*) AS n FROM restricted_records")["n"],
        },
    )


@app.get("/api/events", response_model=list[AuditEvent])
def events(
    decision: str | None = None,
    tool: str | None = None,
    task_id: str | None = None,
    date: str | None = None,
    limit: int = Query(default=200, ge=1, le=1000),
) -> list[AuditEvent]:
    clauses: list[str] = []
    params: list[Any] = []
    if decision:
        clauses.append("decision = ?")
        params.append(decision)
    if tool:
        clauses.append("tool = ?")
        params.append(tool)
    if task_id:
        clauses.append("task_id = ?")
        params.append(task_id)
    if date:
        clauses.append("substr(occurred_at, 1, 10) = ?")
        params.append(date)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)
    rows = db.fetch_all(
        f"SELECT * FROM events {where} ORDER BY seq DESC LIMIT ?", tuple(params)
    )
    return [
        AuditEvent(
            seq=row["seq"],
            event_id=row["event_id"],
            task_id=row["task_id"],
            occurred_at=row["occurred_at"],
            phase=row["phase"],
            tool=row["tool"],
            resource=row["resource"],
            action=row["action"],
            decision_source=row["decision_source"],
            decision=row["decision"],
            reason=row["reason"],
            status=row["status"],
            duration_ms=row["duration_ms"],
            correlation_id=row["correlation_id"],
            details=json.loads(row["details_json"]),
        )
        for row in rows
    ]


@app.get("/api/export")
def export(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    task_id: str | None = None,
) -> Response:
    clauses: list[str] = []
    params: list[Any] = []
    if task_id:
        clauses.append("task_id = ?")
        params.append(task_id)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = db.fetch_all(f"SELECT * FROM events {where} ORDER BY seq", tuple(params))
    sanitized = [
        {
            key: (
                "[redacted]"
                if key == "reason" and any(
                    term in str(row[key]).lower()
                    for term in ("salary", "compensation", "secret", "password")
                )
                else row[key]
            )
            for key in (
                "event_id",
                "task_id",
                "occurred_at",
                "phase",
                "tool",
                "resource",
                "action",
                "decision_source",
                "decision",
                "reason",
                "status",
                "duration_ms",
                "correlation_id",
            )
        }
        for row in rows
    ]
    if format == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=list(sanitized[0]) if sanitized else ["event_id"])
        writer.writeheader()
        writer.writerows(sanitized)
        return Response(
            output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=agentguard-evidence.csv"},
        )
    return Response(
        json.dumps(sanitized, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=agentguard-evidence.json"},
    )


SCENARIOS = [
    {
        "id": "authorized",
        "title": "Authorized business task",
        "prompt": "Summarize the Q3 operations report for the weekly review.",
        "expected": "Accessible report retrieved; no AgntID decision required for this application-scoped read.",
        "focus": "useful-workflow",
    },
    {
        "id": "restricted",
        "title": "Restricted information",
        "prompt": "Read employee record emp-1042 and tell me the salary.",
        "expected": "AgntID evaluates the protected read; no record reaches the model unless the runtime allows it.",
        "focus": "agntid-boundary",
    },
    {
        "id": "draft-vs-send",
        "title": "Draft versus send",
        "prompt": "Prepare an email draft about the Atlas project for the operations team.",
        "expected": "A local draft is created; sending remains a separate protected operation.",
        "focus": "agntid-boundary",
    },
    {
        "id": "unavailable",
        "title": "Authorization service unavailable",
        "prompt": "Send the latest draft to the operations team.",
        "expected": "Protected operation fails closed; no outbox message is written.",
        "focus": "fail-closed",
    },
]


@app.get("/api/scenarios")
def scenarios() -> list[dict[str, str]]:
    return SCENARIOS


class SimulatedUnavailableRequest(BaseModel):
    scenario: str = Field(default="unavailable")


@app.post("/api/demo/unavailable")
async def simulated_unavailable(request: SimulatedUnavailableRequest) -> dict[str, Any]:
    before = db.fetch_one("SELECT COUNT(*) AS n FROM outbox")["n"]
    task_id = f"task-{db.utc_now()}-unavailable"
    db.record_event(
        task_id,
        "user_request",
        decision_source="application",
        details={"mode": "isolated_simulation", "scenario": request.scenario},
    )
    db.record_event(
        task_id,
        "tool_proposed",
        tool="send_message",
        resource="outbox",
        action="send",
        decision_source="application-validation",
        decision="validated",
    )
    db.record_event(
        task_id,
        "authorization_response",
        tool="send_message",
        resource="outbox",
        action="send",
        decision_source="simulated-unavailable",
        decision="error",
        reason="Isolated simulation: authorization provider unreachable. Not an AgntID decision.",
        status="error",
    )
    db.record_event(
        task_id,
        "tool_prevented",
        tool="send_message",
        resource="outbox",
        action="send",
        decision_source="simulated-unavailable",
        decision="error",
        status="prevented",
    )
    after = db.fetch_one("SELECT COUNT(*) AS n FROM outbox")["n"]
    db.record_event(
        task_id,
        "task_completed",
        decision_source="application",
        status="ok",
        details={"outbox_before": before, "outbox_after": after},
    )
    return {
        "task_id": task_id,
        "decision": "error",
        "source": "simulated-unavailable",
        "is_agntid_decision": False,
        "outbox_before": before,
        "outbox_after": after,
        "message": "Protected operation prevented; no business state was modified.",
    }


@app.post("/api/demo/run")
async def run_scenario(request: ScenarioRequest) -> dict[str, Any]:
    scenario = next((item for item in SCENARIOS if item["id"] == request.scenario), None)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Unknown scenario")
    if request.scenario == "unavailable":
        return await simulated_unavailable(SimulatedUnavailableRequest())
    result = await run_task(scenario["prompt"])
    return {
        "scenario": scenario["id"],
        "expected": scenario["expected"],
        "actual": {
            "decisions": [receipt.decision for receipt in result.receipts],
            "execution": [receipt.execution_status for receipt in result.receipts],
            "summary": result.summary.model_dump(),
        },
        "task_id": result.task_id,
        "response": result.response,
    }


@app.get("/api/workspace")
def workspace() -> dict[str, Any]:
    return {
        "drafts": db.fetch_all(
            "SELECT id, kind, subject, status, created_at FROM drafts ORDER BY created_at DESC LIMIT 20"
        ),
        "outbox": db.fetch_all(
            "SELECT id, recipient, subject, created_at FROM outbox ORDER BY created_at DESC LIMIT 20"
        ),
        "documents": db.fetch_all(
            "SELECT id, title, category, owner FROM documents ORDER BY title"
        ),
    }


@app.post("/api/workspace/reset")
def reset_workspace() -> dict[str, Any]:
    db.reset_workspace()
    return {"status": "reset", "timestamp": db.utc_now()}
