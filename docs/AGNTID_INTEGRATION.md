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

Protected tools are hosted by `mcp_server.py` and must be registered as an MCP server in the runtime before policy sync. The tool names and actions are declared in the tool registry. Response parsing now reads the runtime's `__agntid_execution_flow` directly: `allow`/`success` is recorded as `allow`, `denied` or a `denial_step` as `deny`, and `failed` as `error`, with all decisions failing closed.

## Configuration

- `AGNTID_ENABLED=true`
- `AGNTID_MCP_URL=http://127.0.0.1:8082/mcp`
- `AGNTID_AGENT_ID`, `AGNTID_USER_ID`
- `AGNTID_TOOL_PREFIX=agentguard` (the runtime exposed the protected tool as `agentguard_send_message`)
- `AGNTID_ACCESS_TOKEN` is **not needed for the verified local runtime**: its OAuth is disabled/unauthenticated. The variable remains for runtimes that do require OAuth; if used, it is a raw token without a `Bearer` prefix.
- Never place a bootstrap token in `.env`, source, shell history, screenshots or logs. The runtime 2.0.0 bootstrap token was entered only in the local runtime registration UI at `http://127.0.0.1:8080`.

## Live verification (observed)

- Runtime **2.0.0** was registered through the portal bootstrap token entered only at `http://127.0.0.1:8080`. The runtime was healthy and served MCP at `http://127.0.0.1:8082/mcp`. No `AGNTID_ACCESS_TOKEN` was used because local runtime OAuth is disabled/unauthenticated.
- Official SDK **0.2.0** connected after registration and policy sync and listed **7 tools**: `demo_get_ticket`, `agentguard_send_message`, `agntid_task_open`, `agntid_task_close`, `agntid_delegation_open`, `agntid_delegation_close`, `agntid_action_update`.
- The portal had **no Operations/Add Server UI**. The supported method used instead was to edit `/config/mcp-servers.yaml` inside the runtime container using the documented `upstream_mcp` URL schema, adding `id: agentguard`, `url: http://host.docker.internal:8001/mcp`, `prefix: agentguard`, `enabled: true`; then restart the container and click **Sync Policies Now** in the local runtime UI. The demo server configuration was preserved and no security controls were disabled.
- **Genuine runtime decision:** a `send_message` attempt was denied by intent validation (`intent_parsing` failed, `policy_evaluation` skipped, `final_outcome` denied), correlation id `corr-1795859295815668542`, task `task-1c0903e6b5df`; outbox before=0, after=0 — zero side effects.
- A restricted employee record task `task-2834a3d75112` was prevented and no employee record or salary appeared in the response. The evidence establishes that outcome; it is not presented as a distinct runtime denial receipt.
- An explicitly authorized send task `task-b6073c0f5f75` was allowed by the runtime and wrote one synthetic outbox message (before=0, after=1). Report this as an **observed state change**, not a final receipt: the response parser was being corrected in parallel and that fix is not confirmed here.

## Distinctions and status

- Genuine provider decisions are the observed runtime denial and allowance above; only the runtime can produce an authorization decision.
- Application validation events (local checks, synthetic outbox writes) are not authorization decisions. The restricted-record prevention is reported as a verified outcome, not a claimed provider decision.
- Mocked enforcement tests and the isolated outage endpoint remain isolated simulations, not AgntID decisions. Unit tests (mocked SDK) are separate from the live verification above.

## Final parser-confirmed observations

- A genuine allow receipt was parsed from `__agntid_execution_flow`: `status=success`, `final_outcome=success`, `terminal_stage=upstream`, all six steps passed, correlation id `corr-1795863198171409793`. The underlying tool result reported `draft_not_found`, so no message was sent.
- A later controlled run with no draft produced a genuine `intent_parsing` denial (`final_outcome=denied`, policy skipped), and a run with a draft passed intent and policy but failed at `intent_output_shield`, recorded as `error`. Both prevented execution and kept the outbox count at 0. See `docs/SECURITY_FINDING.md`.

## Model key router

`COMMAND_CODE_API_KEY` is read only in the backend from the local `.env`. `app/router.py` validates a generated local proxy key, then forwards requests to `https://api.commandcode.ai/provider/v1/chat/completions`. The application uses only the generated proxy key. Verified with `deepseek/deepseek-v4.1-flash` (exact id; no `-fast` or `-ultrafast` variant) and HTTP 200. No model key is sent to AgntID or stored in receipts/events.

**Status: LIVE VERIFIED (limited scope).** Integration was exercised against a real local runtime 2.0.0 and SDK 0.2.0 with genuine allow, deny and failed outcomes parsed from provider execution flows. No formal security guarantee or compliance claim is made.
