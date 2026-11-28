from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from time import monotonic
from typing import Any, Self
from urllib.parse import urlparse

import agntid

from .config import settings
from .tools import business


@dataclass(frozen=True)
class RuntimeStatus:
    sdk_version: str
    configured: bool
    enabled: bool
    reachable: bool
    tool_count: int
    endpoint: str
    message: str
    checked_at: str


@dataclass(frozen=True)
class EnforcementResult:
    decision: str
    reason: str
    correlation_id: str
    provider_task_id: str
    provider_metadata: dict[str, Any]
    application_metadata: dict[str, Any]
    result: dict[str, Any] | None
    latency_ms: int
    source: str = "agntid-runtime"

    @property
    def executed(self) -> bool:
        return self.decision == "allow" and self.result is not None


def _endpoint_label(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}" if parsed.netloc else "unconfigured"


def _sanitize(value: Any, limit: int = 400) -> str:
    text = str(value or "")
    return text[:limit] if len(text) <= limit else text[:limit] + "…"


def _mapping(value: Any) -> dict[str, Any] | None:
    if isinstance(value, dict):
        return value
    structured = getattr(value, "structured_content", None) or getattr(
        value, "structuredContent", None
    )
    if isinstance(structured, dict):
        nested = structured.get("result")
        if isinstance(nested, dict):
            return nested
        return structured
    return None


async def check_status() -> RuntimeStatus:
    from .db import utc_now

    configured = bool(settings.agntid_enabled and settings.agntid_mcp_url)
    if not configured:
        return RuntimeStatus(
            sdk_version=agntid.__version__,
            configured=False,
            enabled=settings.agntid_enabled,
            reachable=False,
            tool_count=0,
            endpoint=_endpoint_label(settings.agntid_mcp_url),
            message="Runtime authorization is not enabled in this environment.",
            checked_at=utc_now(),
        )
    try:
        async with asyncio.timeout(settings.agntid_timeout_seconds):
            async with agntid.AgntidMCPClient(
                settings.agntid_mcp_url, access_token=settings.agntid_access_token
            ) as client:
                tools = await agntid.get_tools_list(client)
        return RuntimeStatus(
            sdk_version=agntid.__version__,
            configured=True,
            enabled=True,
            reachable=True,
            tool_count=len(tools),
            endpoint=_endpoint_label(settings.agntid_mcp_url),
            message="Connected to AgntID MCP runtime.",
            checked_at=utc_now(),
        )
    except (TimeoutError, ConnectionError, OSError, RuntimeError, ValueError) as exc:
        return RuntimeStatus(
            sdk_version=agntid.__version__,
            configured=True,
            enabled=True,
            reachable=False,
            tool_count=0,
            endpoint=_endpoint_label(settings.agntid_mcp_url),
            message=_sanitize(exc, 200),
            checked_at=utc_now(),
        )


class AgntIDSession:
    def __init__(self, app_task_id: str, prompt: str) -> None:
        self.app_task_id = app_task_id
        self.prompt = prompt
        self.client: Any | None = None
        self.provider_task_id = ""

    async def __aenter__(self) -> Self:
        if not settings.agntid_enabled:
            raise RuntimeError("AGNTID_ENABLED is false; protected execution is unavailable")
        with asyncio.timeout(settings.agntid_timeout_seconds):
            self.client = agntid.AgntidMCPClient(
                settings.agntid_mcp_url, access_token=settings.agntid_access_token
            )
            await self.client.__aenter__()
        self.provider_task_id = agntid.create_task(
            agent_id=settings.agntid_agent_id,
            user_id=settings.agntid_user_id,
            prompt=self.prompt,
        )
        with asyncio.timeout(settings.agntid_timeout_seconds):
            opened = await agntid.send_task_open_details(
                self.client,
                self.provider_task_id,
                settings.agntid_agent_id,
                settings.agntid_user_id,
                self.prompt,
            )
        if not opened.ok:
            raise RuntimeError(f"task_open_rejected: {_sanitize(opened.reason, 160)}")
        return self

    async def __aexit__(self, *args: object) -> None:
        if self.client is None:
            return
        try:
            with asyncio.timeout(settings.agntid_timeout_seconds):
                await agntid.send_task_close(self.client, self.provider_task_id)
        except (TimeoutError, ConnectionError, OSError, RuntimeError, ValueError):
            pass
        await self.client.__aexit__(None, None, None)

    async def execute(
        self, tool_name: str, arguments: dict[str, Any]
    ) -> EnforcementResult:
        started = monotonic()
        if self.client is None or not self.provider_task_id:
            return self._error_result(
                "authorization_session_unavailable", tool_name, arguments, started
            )
        call_arguments = {
            **arguments,
            "agntid_task_id": self.provider_task_id,
        }
        try:
            with asyncio.timeout(settings.agntid_timeout_seconds):
                raw = await agntid.client.call_tool_async(
                    self.client, tool_name, call_arguments
                )
        except (TimeoutError, ConnectionError, OSError, RuntimeError, ValueError) as exc:
            return self._error_result(_sanitize(exc, 180), tool_name, arguments, started)

        payload = _mapping(raw)
        decision = agntid.parse_decision(payload) if payload is not None else None
        is_error = bool(payload and payload.get("isError"))
        if is_error or (decision is not None and not decision.allowed):
            denial = agntid.get_last_denial(clear=True) or {}
            reason = (
                (decision.reason if decision else "")
                or str(denial.get("reason") or "")
                or "Runtime denied the operation."
            )
            return EnforcementResult(
                decision="deny",
                reason=_sanitize(reason),
                correlation_id=(decision.correlation_id if decision else "")
                or str(denial.get("correlation_id") or ""),
                provider_task_id=self.provider_task_id,
                provider_metadata=self._provider_metadata(payload, decision),
                application_metadata={
                    "tool": tool_name,
                    "resource": _sanitize(arguments.get("resource", "")),
                    "app_task_id": self.app_task_id,
                },
                result=None,
                latency_ms=int((monotonic() - started) * 1000),
            )

        clean = agntid.mcp_wrapper.strip_platform_fields(raw)
        content = clean.get("structuredContent") if isinstance(clean, dict) else None
        if isinstance(clean, dict) and "result" in clean and isinstance(clean["result"], dict):
            content = clean["result"]
        if not isinstance(content, dict):
            return self._error_result(
                "unexpected_runtime_response", tool_name, arguments, started, payload
            )
        return EnforcementResult(
            decision="allow",
            reason=(
                decision.reason
                if decision is not None and decision.reason
                else "Runtime accepted the attributed tool call."
            ),
            correlation_id=decision.correlation_id if decision else "",
            provider_task_id=self.provider_task_id,
            provider_metadata=self._provider_metadata(payload, decision),
            application_metadata={
                "tool": tool_name,
                "resource": _sanitize(arguments.get("resource", "")),
                "app_task_id": self.app_task_id,
                "evidence": (
                    "explicit_policy_decision"
                    if decision is not None
                    else "accepted_tool_call"
                ),
            },
            result=content,
            latency_ms=int((monotonic() - started) * 1000),
        )

    def _error_result(
        self,
        reason: str,
        tool_name: str,
        arguments: dict[str, Any],
        started: float,
        payload: dict[str, Any] | None = None,
    ) -> EnforcementResult:
        return EnforcementResult(
            decision="error",
            reason=_sanitize(reason),
            correlation_id="",
            provider_task_id=self.provider_task_id,
            provider_metadata={"runtime_payload": payload} if payload else {},
            application_metadata={
                "tool": tool_name,
                "resource": _sanitize(arguments.get("resource", "")),
                "app_task_id": self.app_task_id,
            },
            result=None,
            latency_ms=int((monotonic() - started) * 1000),
        )

    @staticmethod
    def _provider_metadata(
        payload: dict[str, Any] | None, decision: Any
    ) -> dict[str, Any]:
        if decision is None:
            return {"runtime_response": "accepted_without_decision_object"}
        return {
            "outcome": decision.outcome.value,
            "verdict_code": decision.code,
            "policy_name": _sanitize(decision.policy_name, 120),
            "correlation_id": _sanitize(decision.correlation_id, 120),
            "intent_status": _sanitize(decision.intent_status, 120),
        }


@asynccontextmanager
async def open_session(app_task_id: str, prompt: str) -> AsyncIterator[AgntIDSession]:
    async with AgntIDSession(app_task_id, prompt) as session:
        yield session


def execute_mcp_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    validated = {k: v for k, v in arguments.items() if k != "agntid_task_id"}
    return business.execute_protected_locally(tool_name, validated)
