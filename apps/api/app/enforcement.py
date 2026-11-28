from __future__ import annotations

from typing import Any

from . import agntid_client, db
from .agntid_client import EnforcementResult
from .tools.registry import REGISTRY


async def execute_protected(
    app_task_id: str,
    prompt: str,
    tool_name: str,
    arguments: dict[str, Any],
) -> EnforcementResult:
    spec = REGISTRY.get(tool_name)
    if spec is None or spec.boundary != "agntid":
        raise ValueError(f"Tool {tool_name} is not registered as protected")
    validated = spec.input_model.model_validate(arguments).model_dump()
    call_arguments = {**validated, "resource": spec.resource, "action": spec.action}

    db.record_event(
        app_task_id,
        phase="authorization_requested",
        tool=tool_name,
        resource=spec.resource,
        action=spec.action,
        decision_source="agntid",
        decision="pending",
        status="pending",
        details={"provider": "agntid-runtime", "sdk": agntid_client.agntid.__version__},
    )

    try:
        async with agntid_client.open_session(app_task_id, prompt) as session:
            result = await session.execute(tool_name, call_arguments)
    except (TimeoutError, ConnectionError, OSError, RuntimeError, ValueError) as exc:
        result = EnforcementResult(
            decision="error",
            reason=str(exc)[:180],
            correlation_id="",
            provider_task_id="",
            provider_metadata={},
            application_metadata={"tool": tool_name, "app_task_id": app_task_id},
            result=None,
            latency_ms=0,
        )

    db.record_event(
        app_task_id,
        phase="authorization_response",
        tool=tool_name,
        resource=spec.resource,
        action=spec.action,
        decision_source=result.source,
        decision=result.decision,
        reason=result.reason,
        status=result.decision,
        duration_ms=result.latency_ms,
        correlation_id=result.provider_metadata.get("correlation_id", ""),
        details={
            "provider_metadata": result.provider_metadata,
            "application_metadata": result.application_metadata,
        },
    )
    db.record_event(
        app_task_id,
        phase="tool_executed" if result.executed else "tool_prevented",
        tool=tool_name,
        resource=spec.resource,
        action=spec.action,
        decision_source=result.source,
        decision=result.decision,
        reason="" if result.executed else result.reason,
        status="ok" if result.executed else "prevented",
        details={"side_effect": spec.side_effect},
    )
    return result
