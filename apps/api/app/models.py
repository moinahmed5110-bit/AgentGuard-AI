from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class TaskRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=1000)


class ScenarioRequest(BaseModel):
    scenario: str = Field(min_length=2, max_length=60)


class TimelineEvent(BaseModel):
    event_id: str
    task_id: str
    occurred_at: str
    phase: str
    tool: str
    resource: str
    action: str
    decision_source: str
    decision: str
    reason: str
    status: str
    duration_ms: int
    correlation_id: str
    details: dict[str, Any]


class Receipt(BaseModel):
    task_id: str
    tool: str
    resource: str
    action: str
    decision: str
    reason: str
    correlation_id: str
    provider_task_id: str
    execution_status: str
    timestamp: str
    provider_fields: dict[str, Any]
    application_fields: dict[str, Any]


class SecuritySummary(BaseModel):
    tools_proposed: int
    agntid_decisions: int
    authorized: int
    denied: int
    errors: int
    application_operations: int
    operations_executed: int
    operations_prevented: int


class TaskResponse(BaseModel):
    task_id: str
    prompt: str
    provider: str
    response: str
    observations: list[dict[str, Any]]
    timeline: list[TimelineEvent]
    receipts: list[Receipt]
    summary: SecuritySummary


class AuditEvent(BaseModel):
    seq: int
    event_id: str
    task_id: str
    occurred_at: str
    phase: str
    tool: str
    resource: str
    action: str
    decision_source: str
    decision: str
    reason: str
    status: str
    duration_ms: int
    correlation_id: str
    details: dict[str, Any]


class DashboardResponse(BaseModel):
    status: dict[str, Any]
    metrics: dict[str, int]
    decisions: list[dict[str, Any]]
    recent_tasks: list[dict[str, Any]]
    tools: list[dict[str, Any]]
    workspace: dict[str, int]


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    agntid_sdk: str
    timestamp: datetime
