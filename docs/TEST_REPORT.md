# Test report

Environment: Windows 11, Python 3.13 venv, Node 24.20.0, Next.js 16.4.6, agntid-sdk 0.2.0.

| Check | Command | Result |
| --- | --- | --- |
| Backend unit/API tests | `python -m pytest -q tests` | 20 passed, 1 skipped |
| Integration test | `tests/test_enforcement.py::test_integration_requires_real_runtime` | SKIPPED — BLOCKED (no credentials/runtime) |
| Python lint | `python -m ruff check apps/api/app tests` | pass |
| Frontend lint | `npm run lint` (`eslint .`) | pass |
| TypeScript | `npx tsc --noEmit` | pass |
| Production build | `npm run build` | pass (7 routes) |
| Secret scan | staged diff inspection for key/token patterns | pass |

Unit tests cover typed validation, unknown-tool rejection, restricted-data exclusion, confidential report exclusion, draft versus send, synthetic deletion, denied side effects, unavailable provider fail-closed behavior, audit completeness, export redaction and dashboard aggregation.

Live browser smoke: overview, AI workspace task execution, protected fail-closed receipt and authorization timeline were rendered in a real browser and captured in `docs/screenshots/`. Both local servers were stopped after verification.

Real AgntID observations: **none**. No provider decision was available, so none is claimed.

Simulated demonstration tests: the isolated outage endpoint and mocked enforcement tests are labelled as simulations and never presented as provider decisions.
