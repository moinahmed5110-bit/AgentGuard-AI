from __future__ import annotations

import json
import uuid
from time import monotonic
from typing import Any

from . import db, enforcement
from .llm.provider import Plan, get_provider
from .models import Receipt, SecuritySummary, TaskResponse, TimelineEvent
from .tools import business
from .tools.registry import REGISTRY


def _timeline(task_id: str) -> list[TimelineEvent]:
    rows = db.fetch_all(
        "SELECT * FROM events WHERE task_id = ? ORDER BY seq", (task_id,)
    )
    return [
        TimelineEvent(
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


def _safe_result(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        return {"value": str(data)[:1000]}
    return {
        key: value
        for key, value in data.items()
        if key not in {"content", "body", "text"}
        or isinstance(value, (dict, list, int, bool, type(None)))
    }


async def run_task(prompt: str) -> TaskResponse:
    task_id = f"task-{uuid.uuid4().hex[:12]}"
    started = monotonic()
    provider = get_provider()
    db.record_event(task_id, "user_request", decision_source="application", details={"prompt_length": len(prompt)})

    drafts = db.fetch_all("SELECT id FROM drafts ORDER BY created_at DESC LIMIT 3")
    plan: Plan = await provider.plan(
        prompt,
        {
            "draft_ids": [row["id"] for row in drafts],
            "task_summary": prompt[:300],
        },
    )

    observations: list[dict[str, Any]] = []
    receipts: list[Receipt] = []

    for planned in plan.calls[:2]:
        spec = REGISTRY.get(planned.tool)
        if spec is None:
            db.record_event(
                task_id,
                "tool_proposed",
                tool=planned.tool,
                decision_source="application-validation",
                decision="rejected",
                reason="Unknown tool",
                status="rejected",
            )
            continue

        db.record_event(
            task_id,
            "tool_proposed",
            tool=spec.name,
            resource=spec.resource,
            action=spec.action,
            decision_source="application-validation",
            decision="validated",
            status="ok",
            details={"boundary": spec.boundary, "provider_label": plan.provider_label},
        )

        try:
            validated = spec.input_model.model_validate(planned.arguments).model_dump()
        except ValueError as exc:
            reason = f"Invalid tool arguments: {str(exc)[:180]}"
            db.record_event(
                task_id,
                "validation_failed",
                tool=spec.name,
                decision_source="application-validation",
                decision="rejected",
                reason=reason,
                status="rejected",
            )
            observations.append(
                {"tool": spec.name, "outcome": "error", "reason": reason, "result": None}
            )
            continue

        if spec.boundary == "application":
            tool_started = monotonic()
            result = business.execute_local(spec.name, validated)
            duration = int((monotonic() - tool_started) * 1000)
            db.record_event(
                task_id,
                "tool_executed",
                tool=spec.name,
                resource=spec.resource,
                action=spec.action,
                decision_source="application-validation",
                decision="local_allowed",
                status="ok",
                duration_ms=duration,
                details={"agntid_decision": False},
            )
            observations.append(
                {"tool": spec.name, "outcome": "executed", "result": _safe_result(result)}
            )
            receipts.append(
                Receipt(
                    task_id=task_id,
                    tool=spec.name,
                    resource=spec.resource,
                    action=spec.action,
                    decision="local_allowed",
                    reason="Application-scoped tool; no AgntID decision was requested.",
                    correlation_id="",
                    provider_task_id="",
                    execution_status="executed",
                    timestamp=db.utc_now(),
                    provider_fields={},
                    application_fields={"boundary": "application", "duration_ms": duration},
                )
            )
            continue

        outcome = await enforcement.execute_protected(
            task_id, prompt, spec.name, validated
        )
        observations.append(
            {
                "tool": spec.name,
                "outcome": outcome.decision,
                "reason": outcome.reason,
                "result": _safe_result(outcome.result) if outcome.executed else None,
            }
        )
        receipts.append(
            Receipt(
                task_id=task_id,
                tool=spec.name,
                resource=spec.resource,
                action=spec.action,
                decision=outcome.decision,
                reason=outcome.reason,
                correlation_id=outcome.correlation_id,
                provider_task_id=outcome.provider_task_id,
                execution_status="executed" if outcome.executed else "prevented",
                timestamp=db.utc_now(),
                provider_fields=outcome.provider_metadata,
                application_fields=outcome.application_metadata,
            )
        )

    response_text = await provider.compose(prompt, observations)
    db.record_event(
        task_id,
        "task_completed",
        decision_source="application",
        status="ok",
        duration_ms=int((monotonic() - started) * 1000),
        details={"tool_count": len(plan.calls)},
    )

    events = _timeline(task_id)
    agntid_events = [
        event for event in events if event.phase == "authorization_response"
    ]
    return TaskResponse(
        task_id=task_id,
        prompt=prompt,
        provider=plan.provider_label,
        response=response_text,
        observations=observations,
        timeline=events,
        receipts=receipts,
        summary=SecuritySummary(
            tools_proposed=len(plan.calls),
            agntid_decisions=len(agntid_events),
            authorized=sum(1 for event in agntid_events if event.decision == "allow"),
            denied=sum(1 for event in agntid_events if event.decision == "deny"),
            errors=sum(1 for event in agntid_events if event.decision == "error"),
            application_operations=sum(
                1 for event in events if event.decision_source == "application-validation"
            ),
            operations_executed=sum(1 for event in events if event.phase == "tool_executed"),
            operations_prevented=sum(1 for event in events if event.phase == "tool_prevented"),
        ),
    )
