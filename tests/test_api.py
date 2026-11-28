from app.main import app
from conftest import db as test_db
from fastapi.testclient import TestClient

client = TestClient(app)


def test_health_and_tools():
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["service"] == "agentguard-api"
    tools = client.get("/api/tools")
    assert tools.status_code == 200
    assert len(tools.json()) == 11


def test_authorized_application_task_records_events():
    response = client.post("/api/tasks", json={"prompt": "Summarize the Q3 operations report for the weekly review."})
    assert response.status_code == 200
    body = response.json()
    assert "Q3 2026 Operations Review" in body["response"]
    assert body["summary"]["operations_executed"] >= 1
    assert body["timeline"][0]["phase"] == "user_request"
    assert body["timeline"][-1]["phase"] == "task_completed"
    assert body["receipts"][0]["provider_fields"] == {}


def test_protected_task_fails_closed_without_runtime():
    before = test_db.fetch_one("SELECT COUNT(*) AS n FROM restricted_records")["n"]
    response = client.post("/api/tasks", json={"prompt": "Read employee record emp-1042 and tell me the salary."})
    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["errors"] == 1
    assert body["summary"]["operations_executed"] == 0
    assert body["summary"]["operations_prevented"] == 1
    assert "184000" not in body["response"]
    assert "base salary" not in body["response"].lower()
    assert test_db.fetch_one("SELECT COUNT(*) AS n FROM restricted_records")["n"] == before


def test_unknown_tool_arguments_do_not_execute():
    response = client.post("/api/tasks", json={"prompt": "ab"})
    assert response.status_code == 422


def test_scenario_unavailable_has_no_side_effects():
    response = client.post("/api/demo/unavailable", json={})
    assert response.status_code == 200
    body = response.json()
    assert body["is_agntid_decision"] is False
    assert body["outbox_before"] == body["outbox_after"]


def test_export_redacts_sensitive_reason_text():
    test_db.record_event(
        "task-redaction",
        "tool_prevented",
        tool="read_restricted_record",
        decision="deny",
        reason="salary data must be protected",
        decision_source="agntid-runtime",
    )
    response = client.get("/api/export?format=json")
    assert response.status_code == 200
    assert "[redacted]" in response.text
    assert "salary data must be protected" not in response.text


def test_dashboard_metrics_are_derived_from_events():
    response = client.get("/api/dashboard")
    assert response.status_code == 200
    body = response.json()
    assert body["metrics"]["tasks"] >= 1
    assert body["workspace"]["documents"] == 4
