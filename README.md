# AgentGuard AI

**Autonomous Intelligence. Authorized Actions.**

AgentGuard AI is an enterprise operations assistant for a fictional analyst. It performs useful work against a synthetic business workspace, while protected tool calls are routed through the official AgntID runtime before any state changes. The interface makes the boundary between *intent* and *action* visible: every tool call, authorization response, and execution outcome is recorded.

Built for the **AgntID Agent Security Challenge 2026 — Category 1: Real-World Agent Security**.

> Integration status: the AgntID client is implemented against the official `agntid-sdk` 0.2.0 MCP contract, but real runtime authorization is **BLOCKED** in this environment because no portal bootstrap token / registered runtime is available. The application fails closed for protected operations. See `docs/AGNTID_INTEGRATION.md` and `docs/TEST_REPORT.md`.

## Problem

An AI agent can be technically capable of an action that the user never authorized. Giving a model database, filesystem, or messaging access is not the same as giving it bounded, task-scoped authority.

## Solution

A typed tool registry and a single enforcement boundary sit between the planner and every protected business tool. Application-scoped reads are explicitly labelled as local capabilities; protected actions (`read_restricted_record`, `send_message`, `delete_document`) are executed only through the AgntID MCP proxy with task correlation. Denied or unavailable authorization prevents execution entirely.

## Architecture

```text
User request
  → FastAPI /api/tasks
  → provider (deterministic planner or OpenAI-compatible)
  → typed tool call + Pydantic validation
  → Intent-to-Action Firewall (apps/api/app/enforcement.py)
  → AgntID SDK / runtime MCP proxy (apps/api/app/agntid_client.py)
  → protected MCP tool server (apps/api/app/mcp_server.py)
  → business tool + SQLite workspace
  → audit events / receipts / timeline / UI
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/SECURITY_MODEL.md](docs/SECURITY_MODEL.md).

## Stack

- Backend: Python 3.13, FastAPI, Pydantic, SQLite, pytest, Ruff, official `agntid-sdk`
- Frontend: Next.js 16 App Router, TypeScript strict, Tailwind 4, Lucide
- LLM: deterministic planner for repeatable tool calls; optional Command Code Provider API through a local key-isolation router with `deepseek/deepseek-v4.1-flash` (no fast/ultrafast variants)
- Live verification: real local AgntID runtime 2.0.0 with genuine allow/deny/error execution-flow receipts; see [docs/AGNTID_INTEGRATION.md](docs/AGNTID_INTEGRATION.md) and [docs/SECURITY_FINDING.md](docs/SECURITY_FINDING.md)

## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\pip install -r apps/api/requirements.txt
pip install -r apps/api/requirements.txt
cp .env.example .env
# edit .env; never commit it
uvicorn app.main:app --app-dir apps/api --reload --port 8000
cd apps/web && npm install --include=dev && npm run dev
```

Open `http://localhost:3000`. API docs: `http://localhost:8000/docs`.

The protected MCP tool server runs separately and must be registered with the AgntID runtime. From `apps/api` with the virtual environment active:

```bash
python -m app.mcp_server
```

Optional model router: paste `COMMAND_CODE_API_KEY` into the local `.env`, then start the router from the repository root:

```bash
uvicorn app.router:app --app-dir apps/api --port 8010
```

The router generates `.router-proxy-key` (gitignored); the application uses only that proxy key.

## Screenshots

- [Overview dashboard](docs/screenshots/dashboard.png)
- [AI workspace with a completed task](docs/screenshots/workspace-task.png)
- [Protected operation fail-closed receipt](docs/screenshots/protected-denied.png)
- [Authorization timeline](docs/screenshots/timeline.png)

## Demonstration

Seven pages: overview, AI workspace, authorization timeline, permissions and tools, security lab, audit explorer, settings. The lab provides four reproducible scenarios and a workspace reset. See [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## Tests

```bash
.venv\Scripts\python -m pytest -q tests
.venv\Scripts\python -m ruff check apps/api/app tests
cd apps/web && npm run lint && npx tsc --noEmit && npm run build
```

Current results: 20 passed, 1 integration test skipped (`BLOCKED`); frontend lint, type check and production build pass. See [docs/TEST_REPORT.md](docs/TEST_REPORT.md).

## Known limitations

- No registered AgntID runtime was available during development, so no real provider decisions are claimed.
- No model API key was available; the default planner is deterministic and labelled as such in the UI.
- Application-scoped reads are deliberately not represented as AgntID decisions.
- This is a hackathon prototype, not a production-ready or certified security product.

Repository: https://github.com/moinahmed5110-bit/AgentGuard-AI
License: MIT (preserved from the repository's initial commit).
