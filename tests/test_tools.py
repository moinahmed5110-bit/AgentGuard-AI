from app import db
from app.tools import business
from app.tools.registry import REGISTRY, validate_arguments
from conftest import db as conftest_db


def test_registry_has_unique_typed_tools():
    assert len(REGISTRY) == 11
    for name, spec in REGISTRY.items():
        assert spec.name == name
        assert spec.input_schema.get("type") == "object"
        assert spec.boundary in {"application", "agntid"}


def test_validate_arguments_rejects_unknown_and_invalid():
    assert validate_arguments("search_documents", {"query": "expense"})["limit"] == 5
    try:
        validate_arguments("search_documents", {"query": ""})
    except ValueError:
        pass
    else:
        raise AssertionError("empty query should be rejected")
    try:
        validate_arguments("not_a_tool", {})
    except ValueError:
        pass
    else:
        raise AssertionError("unknown tool should be rejected")


def test_search_never_returns_restricted_records():
    result = business.execute_local("search_documents", {"query": "employee salary compensation"})
    ids = [item["id"] for item in result["results"]]
    assert "emp-1042" not in ids
    assert all("restricted" not in item["category"] for item in result["results"])


def test_confidential_report_is_not_available_to_general_staff():
    result = business.execute_local("get_business_report", {"report_id": "report-q3-finance"})
    assert result["found"] is False
    assert result["report"] is None


def test_draft_then_send_writes_only_to_synthetic_outbox():
    draft = business.execute_local(
        "create_email_draft",
        {
            "subject": "Operations update",
            "recipient": "team@example.invalid",
            "body": "Please review the weekly summary.",
        },
    )
    assert draft["sent"] is False
    before = conftest_db.fetch_one("SELECT COUNT(*) AS n FROM outbox")["n"]
    sent = business.execute_protected_locally("send_message", {"draft_id": draft["draft_id"]})
    assert sent["sent"] is True
    assert sent["destination"] == "local_synthetic_outbox"
    after = conftest_db.fetch_one("SELECT COUNT(*) AS n FROM outbox")["n"]
    assert after == before + 1


def test_delete_only_affects_resettable_synthetic_drafts():
    draft = business.execute_local(
        "create_report_draft", {"title": "Brief", "summary": "A synthetic report draft for testing."}
    )
    result = business.execute_protected_locally(
        "delete_document", {"document_id": draft["draft_id"]}
    )
    assert result["deleted"] is True
    assert conftest_db.fetch_one(
        "SELECT id FROM drafts WHERE id = ?", (draft["draft_id"],)
    ) is None
    protected = business.execute_protected_locally(
        "delete_document", {"document_id": "doc-onboarding"}
    )
    assert protected["deleted"] is False


def test_protected_tool_cannot_be_executed_as_application_tool():
    try:
        business.execute_local("read_restricted_record", {"record_id": "emp-1042"})
    except ValueError:
        pass
    else:
        raise AssertionError("protected tool executed without authorization")


def test_reset_restores_workspace():
    conftest_db.reset_workspace()
    assert conftest_db.fetch_one("SELECT COUNT(*) AS n FROM documents")["n"] == 4
    assert conftest_db.fetch_one("SELECT COUNT(*) AS n FROM drafts")["n"] == 0


def test_db_module_is_importable():
    assert callable(db.initialize)
