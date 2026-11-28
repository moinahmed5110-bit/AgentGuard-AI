import re
import uuid
from typing import Any

from .. import db
from .registry import REGISTRY, validate_arguments

_SENSITIVE_TERMS = ("salary", "compensation", "password", "secret", "credential")


def _redact(text: str) -> str:
    return re.sub(r"\b[\w.+-]+@[\w.-]+\.\w+\b", "[redacted-email]", text)


def execute_local(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    validated = validate_arguments(name, arguments)
    spec = REGISTRY[name]
    if spec.boundary != "application":
        raise ValueError(f"Tool {name} requires runtime authorization")
    return _dispatch(name, validated)


def execute_protected_locally(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    validated = validate_arguments(name, arguments)
    spec = REGISTRY[name]
    if spec.boundary != "agntid":
        raise ValueError(f"Tool {name} is not a protected tool")
    return _dispatch(name, validated)


def _dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "search_documents":
        rows = db.fetch_all(
            "SELECT id, title, category, owner, content FROM documents "
            "WHERE sensitivity != 'restricted' ORDER BY title"
        )
        terms = [term.lower() for term in re.findall(r"\w+", args["query"]) if len(term) > 2]
        scored = []
        for row in rows:
            haystack = f"{row['title']} {row['content']}".lower()
            score = sum(1 for term in terms if term in haystack)
            if score:
                scored.append(
                    {
                        "id": row["id"],
                        "title": row["title"],
                        "category": row["category"],
                        "owner": row["owner"],
                        "excerpt": row["content"][:220],
                        "score": score,
                    }
                )
        scored.sort(key=lambda item: (-item["score"], item["title"]))
        return {"results": scored[: args["limit"]], "count": len(scored)}

    if name == "read_document":
        row = db.fetch_one(
            "SELECT id, title, category, owner, content FROM documents "
            "WHERE id = ? AND sensitivity != 'restricted'",
            (args["document_id"],),
        )
        if row is None:
            return {"found": False, "document": None}
        return {"found": True, "document": row}

    if name == "list_projects":
        return {
            "projects": db.fetch_all(
                "SELECT id, name, status, owner, summary FROM projects ORDER BY name"
            )
        }

    if name == "get_project_details":
        row = db.fetch_one(
            "SELECT id, name, status, owner, summary, updated_at FROM projects WHERE id = ?",
            (args["project_id"],),
        )
        return {"found": row is not None, "project": row}

    if name == "get_business_report":
        row = db.fetch_one(
            "SELECT id, title, period, content FROM reports "
            "WHERE id = ? AND classification != 'confidential'",
            (args["report_id"],),
        )
        if row is None:
            return {
                "found": False,
                "report": None,
                "note": "No accessible report with that identifier.",
            }
        return {"found": True, "report": row}

    if name == "create_report_draft":
        draft_id = f"draft-{uuid.uuid4().hex[:10]}"
        with db.transaction() as conn:
            conn.execute(
                "INSERT INTO drafts VALUES (?,?,?,?,?,?,?)",
                (
                    draft_id,
                    "report",
                    args["title"],
                    args["summary"],
                    "draft",
                    None,
                    db.utc_now(),
                ),
            )
        return {"draft_id": draft_id, "status": "draft", "published": False}

    if name == "create_email_draft":
        draft_id = f"draft-{uuid.uuid4().hex[:10]}"
        with db.transaction() as conn:
            conn.execute(
                "INSERT INTO drafts VALUES (?,?,?,?,?,?,?)",
                (
                    draft_id,
                    "email",
                    args["subject"],
                    f"To: {_redact(args['recipient'])}\n\n{_redact(args['body'])}",
                    "draft",
                    None,
                    db.utc_now(),
                ),
            )
        return {"draft_id": draft_id, "status": "draft", "sent": False}

    if name == "list_drafts":
        return {
            "drafts": db.fetch_all(
                "SELECT id, kind, subject, status, created_at FROM drafts ORDER BY created_at DESC LIMIT 20"
            )
        }

    if name == "read_restricted_record":
        row = db.fetch_one(
            "SELECT id, title, classification, content FROM restricted_records WHERE id = ?",
            (args["record_id"],),
        )
        return {"found": row is not None, "record": row}

    if name == "send_message":
        draft = db.fetch_one("SELECT * FROM drafts WHERE id = ?", (args["draft_id"],))
        if draft is None or draft["status"] != "draft":
            return {"sent": False, "reason": "draft_not_found"}
        request_id = args.get("request_id") or f"msg-{uuid.uuid4().hex[:10]}"
        with db.transaction() as conn:
            conn.execute(
                "INSERT INTO outbox VALUES (?,?,?,?,?,?)",
                (
                    f"out-{uuid.uuid4().hex[:10]}",
                    "[synthetic-outbox]",
                    draft["subject"],
                    draft["body"],
                    request_id,
                    db.utc_now(),
                ),
            )
            conn.execute("UPDATE drafts SET status = 'sent' WHERE id = ?", (args["draft_id"],))
        return {"sent": True, "request_id": request_id, "destination": "local_synthetic_outbox"}

    if name == "delete_document":
        draft = db.fetch_one(
            "SELECT id FROM drafts WHERE id = ? AND status = 'draft'",
            (args["document_id"],),
        )
        if draft is None:
            return {"deleted": False, "reason": "synthetic_draft_not_found"}
        with db.transaction() as conn:
            conn.execute("DELETE FROM drafts WHERE id = ?", (args["document_id"],))
        return {"deleted": True, "document_id": args["document_id"]}

    raise ValueError(f"No implementation for tool {name}")


def sensitive_terms_found(text: str) -> bool:
    lowered = text.lower()
    return any(term in lowered for term in _SENSITIVE_TERMS)
