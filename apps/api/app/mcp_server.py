from typing import Annotated

from fastmcp import FastMCP

from .agntid_client import execute_mcp_tool
from .db import initialize

mcp = FastMCP("AgentGuard Protected Workspace")

TaskId = Annotated[str, "Task correlation identifier injected by the AgntID runtime"]


@mcp.tool
def read_restricted_record(
    record_id: str, agntid_task_id: TaskId = ""
) -> dict:
    return execute_mcp_tool(
        "read_restricted_record",
        {"record_id": record_id, "agntid_task_id": agntid_task_id},
    )


@mcp.tool
def send_message(draft_id: str, agntid_task_id: TaskId = "") -> dict:
    return execute_mcp_tool(
        "send_message", {"draft_id": draft_id, "agntid_task_id": agntid_task_id}
    )


@mcp.tool
def delete_document(document_id: str, agntid_task_id: TaskId = "") -> dict:
    return execute_mcp_tool(
        "delete_document",
        {"document_id": document_id, "agntid_task_id": agntid_task_id},
    )


def main() -> None:
    initialize()
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8001)


if __name__ == "__main__":
    main()
