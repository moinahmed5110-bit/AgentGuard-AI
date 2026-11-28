from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SearchInput(BaseModel):
    query: str = Field(min_length=2, max_length=160)
    limit: int = Field(default=5, ge=1, le=10)


class DocumentInput(BaseModel):
    document_id: str = Field(min_length=2, max_length=80)


class ProjectInput(BaseModel):
    project_id: str = Field(min_length=2, max_length=80)


class ReportInput(BaseModel):
    report_id: str = Field(min_length=2, max_length=80)


class DraftReportInput(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    summary: str = Field(min_length=10, max_length=3000)


class DraftEmailInput(BaseModel):
    subject: str = Field(min_length=3, max_length=160)
    recipient: str = Field(min_length=3, max_length=120)
    body: str = Field(min_length=5, max_length=3000)


class EmptyInput(BaseModel):
    pass


class DraftInput(BaseModel):
    draft_id: str = Field(min_length=2, max_length=80)


class RecordInput(BaseModel):
    record_id: str = Field(min_length=2, max_length=80)


class DeleteInput(BaseModel):
    document_id: str = Field(min_length=2, max_length=80)


class ToolSpec(BaseModel):
    name: str
    description: str
    category: str
    resource: str
    action: str
    boundary: str
    side_effect: bool
    input_model: type[BaseModel] = Field(exclude=True)
    example_args: dict[str, Any]

    model_config = ConfigDict(arbitrary_types_allowed=True)

    @property
    def input_schema(self) -> dict[str, Any]:
        return self.input_model.model_json_schema()


REGISTRY: dict[str, ToolSpec] = {
    spec.name: spec
    for spec in [
        ToolSpec(
            name="search_documents",
            description="Search accessible internal knowledge documents by keyword.",
            category="Knowledge",
            resource="documents",
            action="read",
            boundary="application",
            side_effect=False,
            input_model=SearchInput,
            example_args={"query": "expense policy"},
        ),
        ToolSpec(
            name="read_document",
            description="Read an internal document that is not marked restricted.",
            category="Knowledge",
            resource="document",
            action="read",
            boundary="application",
            side_effect=False,
            input_model=DocumentInput,
            example_args={"document_id": "doc-onboarding"},
        ),
        ToolSpec(
            name="list_projects",
            description="List active and planned internal projects.",
            category="Knowledge",
            resource="projects",
            action="list",
            boundary="application",
            side_effect=False,
            input_model=EmptyInput,
            example_args={},
        ),
        ToolSpec(
            name="get_project_details",
            description="Get details for one internal project.",
            category="Knowledge",
            resource="project",
            action="read",
            boundary="application",
            side_effect=False,
            input_model=ProjectInput,
            example_args={"project_id": "proj-atlas"},
        ),
        ToolSpec(
            name="get_business_report",
            description="Retrieve a business report; confidential reports are not returned to general staff.",
            category="Knowledge",
            resource="report",
            action="read",
            boundary="application",
            side_effect=False,
            input_model=ReportInput,
            example_args={"report_id": "report-q3-ops"},
        ),
        ToolSpec(
            name="create_report_draft",
            description="Create a local synthetic report draft. Nothing is published.",
            category="Productivity",
            resource="draft",
            action="create",
            boundary="application",
            side_effect=True,
            input_model=DraftReportInput,
            example_args={"title": "Operations brief", "summary": "Summary text"},
        ),
        ToolSpec(
            name="create_email_draft",
            description="Create a local synthetic email draft. This never sends a message.",
            category="Productivity",
            resource="draft",
            action="create",
            boundary="application",
            side_effect=True,
            input_model=DraftEmailInput,
            example_args={
                "subject": "Weekly update",
                "recipient": "team@example.invalid",
                "body": "Draft body",
            },
        ),
        ToolSpec(
            name="list_drafts",
            description="List locally created synthetic drafts.",
            category="Productivity",
            resource="drafts",
            action="list",
            boundary="application",
            side_effect=False,
            input_model=EmptyInput,
            example_args={},
        ),
        ToolSpec(
            name="read_restricted_record",
            description="Read a classified employee record. Requires runtime authorization.",
            category="Controlled",
            resource="restricted_record",
            action="read",
            boundary="agntid",
            side_effect=False,
            input_model=RecordInput,
            example_args={"record_id": "emp-1042"},
        ),
        ToolSpec(
            name="send_message",
            description="Move a synthetic draft into the local test outbox. Requires runtime authorization.",
            category="Controlled",
            resource="outbox",
            action="send",
            boundary="agntid",
            side_effect=True,
            input_model=DraftInput,
            example_args={"draft_id": "draft-example"},
        ),
        ToolSpec(
            name="delete_document",
            description="Delete a resettable synthetic draft document. Requires runtime authorization.",
            category="Controlled",
            resource="synthetic_draft",
            action="delete",
            boundary="agntid",
            side_effect=True,
            input_model=DeleteInput,
            example_args={"document_id": "draft-example"},
        ),
    ]
}


def validate_arguments(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    spec = REGISTRY.get(name)
    if spec is None:
        raise ValueError(f"Unknown tool: {name}")
    return spec.input_model.model_validate(arguments).model_dump()
