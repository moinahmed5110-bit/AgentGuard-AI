# AgntID integration

## Verified documentation

- Hackathon guide: https://agntid-ai.github.io/agntid-hackathon/nov-28/
- Official SDK: https://github.com/AGNTID-AI/agntid-python (`agntid-sdk` 0.2.0)
- Shared runtime setup: https://github.com/AGNTID-AI/agntid-python/blob/main/examples/README.md
- AgntID llms.txt: https://agntid.ai/llms.txt

## Implemented contract

`agntid_client.py` follows the SDK's documented flow:

1. `AgntidMCPClient(AGNTID_MCP_URL, access_token=...)`
2. `create_task(agent_id, user_id, prompt)`
3. `send_task_open_details(client, task_id, ...)` with fail-closed handling if task open is rejected
4. `client.call_tool_async(name, {**arguments, "agntid_task_id": task_id})` for every protected operation
5. `send_task_close` on session exit
6. Parse provider decisions with `agntid.parse_decision`, denials with `agntid.get_last_denial`, strip provider-only fields with `agntid.mcp_wrapper.strip_platform_fields`

Protected tools are hosted by `mcp_server.py` and must be registered as an MCP server in the runtime portal. The tool names and actions are declared in the tool registry.

## Configuration

- `AGNTID_ENABLED=true`
- `AGNTID_MCP_URL` (default `http://127.0.0.1:8082/mcp`)
- `AGNTID_AGENT_ID`, `AGNTID_USER_ID`
- `AGNTID_ACCESS_TOKEN` only when OAuth is required; raw token, no `Bearer` prefix
- Never place a bootstrap token in `.env`, source, shell history, screenshots or logs. Bootstrap tokens are entered only in the local runtime registration UI.

## Status

**BLOCKED.** No portal account, bootstrap token, registered runtime, MCP access token, or reachable runtime was available in the development environment. Unit tests use a mocked SDK session and are explicitly separate from integration results. No response in the application is presented as a genuine AgntID decision unless it came from the connected runtime.

To complete integration, register a runtime using the official guide, register the protected MCP server, approve its tool classifications in the portal, set the environment variables above, then run the integration test with credentials present.
