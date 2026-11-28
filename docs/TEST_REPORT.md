# Test report

Environment: Windows 11, Python 3.13 venv, Node 24.20.0, Next.js 16.4.6, agntid-sdk 0.2.0.

| Check | Command | Result |
| --- | --- | --- |
| Backend unit/API tests | `python -m pytest -q tests` | 20 passed, 1 skipped |
| Integration pytest | `tests/test_enforcement.py::test_integration_requires_real_runtime` | SKIPPED — requires a real runtime; live verification below was performed separately |
| Python lint | `python -m ruff check apps/api/app tests` | passed |
| Frontend lint | `npm run lint` (`eslint .`) | passed |
| TypeScript | `npx tsc --noEmit` | passed |
| Production build | `npm run build` | passed (7 routes) |
| Secret scan | changed-file inspection for key/token patterns | passed (two matches were env-variable names in code, not values) |

Unit tests cover typed validation, unknown-tool rejection, restricted-data exclusion, confidential report exclusion, draft versus send, synthetic deletion, denied side effects, unavailable provider fail-closed behavior, audit completeness, export redaction and dashboard aggregation. They use a mocked SDK session and are **distinct from live verification**.

## Live verification (separate from unit tests)

- Runtime 2.0.0 was registered using a portal bootstrap token entered only at `http://127.0.0.1:8080`. Runtime healthy; MCP at `http://127.0.0.1:8082/mcp`; local runtime OAuth disabled/unauthenticated, so no `AGNTID_ACCESS_TOKEN` was needed.
- Official SDK 0.2.0 connected after registration and policy sync and listed 7 tools: `demo_get_ticket`, `agentguard_send_message`, `agntid_task_open`, `agntid_task_close`, `agntid_delegation_open`, `agntid_delegation_close`, `agntid_action_update`.
- No Operations/Add Server UI existed in the portal. The supported method used was editing `/config/mcp-servers.yaml` inside the runtime container with the documented `upstream_mcp` URL schema (`id: agentguard`, `url: http://host.docker.internal:8001/mcp`, `prefix: agentguard`, `enabled: true`), restarting the container, then clicking **Sync Policies Now** in the local runtime UI. Demo server configuration was preserved; no security controls were disabled.
- **Genuine runtime decision:** `send_message` denied by intent validation (`intent_parsing` failed, `policy_evaluation` skipped, `final_outcome` denied), correlation id `corr-1795859295815668542`, task `task-1c0903e6b5df`; outbox before=0, after=0 (zero side effects).
- Restricted employee record task `task-2834a3d75112` was prevented; no record or salary appeared in the response. Reported as a verified outcome, not as a distinct provider decision.
- Genuine allow receipt parsed after the parser fix: `status=success`, `final_outcome=success`, `terminal_stage=upstream`, correlation id `corr-1795863198171409793` (task `task-6aafc683247b`). The underlying tool result was `draft_not_found`, so no outbox message was written.
- Controlled target-state comparison: no-draft send was denied at `intent_parsing` (outbox 0); with-draft send passed intent and policy but failed at `intent_output_shield`, recorded as `error`, with outbox still 0. See `docs/SECURITY_FINDING.md`.
- Model router verified with Command Code Provider API using exact model `deepseek/deepseek-v4.1-flash`: HTTP 200, one choice returned. Real key is read only from `.env` by the router; the application uses a generated proxy key.
- Video tooling: `imageio-ffmpeg 0.8.2` installed in venv, bundled ffmpeg 9.0.2, Microsoft Zira Desktop voice confirmed; `scripts/build_demo_video.py --check` passed with ~2:51 narration.

Earlier live browser smoke: overview, AI workspace task execution, protected fail-closed receipt and authorization timeline were rendered in a real browser and captured in `docs/screenshots/`. Both local servers were stopped after that verification.

Simulated demonstration tests: the isolated outage endpoint and mocked enforcement tests are labelled as simulations and never presented as provider decisions.
