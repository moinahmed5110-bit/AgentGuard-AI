# Security model

## Controls

- Deny by default: protected operations are prevented when authorization is disabled, unreachable, timed out, rejected, or returns an unexpected shape.
- Server-side enforcement: the browser cannot approve an action; only the runtime can produce a provider decision.
- Typed validation: every tool call is validated with Pydantic before any dispatch.
- Tool allowlist: only names in the registry can be invoked; unknown tools are rejected.
- Resource-level metadata: each tool declares resource and action for audit and shortlist correlation.
- Local-only side effects: messaging writes to a synthetic outbox; deletion affects resettable synthetic drafts.
- No model access to SQLite, filesystem or external services.
- Bounded planner (at most two tool calls) and request timeouts.
- CORS restricted to configured localhost origins; no credentials sent to the browser.
- Sanitized export redacts sensitive reason text; secrets are never logged.

## Distinctions

- `agntid-runtime` events are genuine provider observations.
- `application-validation` events are local checks, explicitly *not* authorization decisions.
- `simulated-unavailable` events are isolated tests, explicitly *not* AgntID decisions.
- Mocked unit tests are not live verification.

## Live verification (observed, limited scope)

- Runtime 2.0.0 was registered with a bootstrap token entered only at `http://127.0.0.1:8080`; runtime healthy, MCP at `http://127.0.0.1:8082/mcp`. Local runtime OAuth is disabled/unauthenticated, so no `AGNTID_ACCESS_TOKEN` was needed. Official SDK 0.2.0 listed 7 tools after registration and policy sync.
- **Genuine provider decision:** a `send_message` attempt was denied by intent validation (`intent_parsing` failed, `policy_evaluation` skipped, `final_outcome` denied), correlation id `corr-1795859295815668542`, task `task-1c0903e6b5df`; outbox before=0, after=0 — zero side effects.
- Restricted employee record task `task-2834a3d75112` was prevented and no record or salary appeared in the response. This is a verified outcome, not claimed as a distinct provider denial receipt.
- Explicitly authorized send task `task-b6073c0f5f75` was allowed by the runtime; one synthetic outbox message was written (before=0, after=1). This is an observed state change, not a final receipt: the response parser was being corrected in parallel and that fix is not confirmed here.
- The protected MCP server was configured by editing `/config/mcp-servers.yaml` inside the runtime container (`id: agentguard`, `url: http://host.docker.internal:8001/mcp`, `prefix: agentguard`, `enabled: true`) and clicking `Sync Policies Now`, because the portal had no Operations/Add Server UI. The demo server configuration was preserved and no security controls were disabled.

## Trust boundaries and limitations

Retrieved documents are untrusted data. The deterministic planner is not an authority. This prototype does not implement human approval, formal compliance, production identity management or hardening beyond the controls above. Provider decisions observed in the local runtime are limited to the live cases listed above; the parallel parser correction and a final parsed receipt for the allowed send are not confirmed. These observations do not constitute a formal security guarantee.
