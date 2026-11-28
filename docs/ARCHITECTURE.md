# Architecture

## Modules

- `apps/api/app/config.py` — environment configuration; no secrets in source.
- `apps/api/app/db.py` — SQLite schema, synthetic seed data, event recording, reset.
- `apps/api/app/tools/registry.py` — tool identifiers, typed Pydantic inputs, resource/action metadata, execution boundary.
- `apps/api/app/tools/business.py` — real local business operations (no AgntID calls).
- `apps/api/app/agntid_client.py` — the only module that talks to AgntID; uses the SDK's `AgntidMCPClient`, `create_task`, `send_task_open_details`, `send_task_close`, and `client.call_tool_async` through the documented task-correlation contract.
- `apps/api/app/enforcement.py` — Intent-to-Action Firewall; validates and routes protected calls, fails closed, records authorization and execution events.
- `apps/api/app/mcp_server.py` — FastMCP server hosting protected tools behind the runtime proxy.
- `apps/api/app/llm/provider.py` — provider abstraction; deterministic planner and OpenAI-compatible implementation.
- `apps/api/app/orchestrator.py` — bounded execution loop, observations, receipts, security summary.
- `apps/api/app/main.py` — HTTP API, dashboard aggregates, filters and sanitized export.
- `apps/web` — seven Next.js pages consuming typed API client.

## Trust boundaries

1. Model output is a *proposal*, never direct authority. Tool calls are validated against Pydantic schemas before dispatch.
2. Only `agntid_client.py` contacts the runtime; business tools never do.
3. Protected tools execute only inside the MCP server behind the runtime. Without a reachable runtime, no protected operation runs.
4. Retrieved document text is displayed as untrusted data and never treated as instructions.
5. Provider-generated receipt fields are stored separately from application-generated fields.

## Event model

Events are append-only rows with task ID, timestamp, phase, tool, resource, action, decision source, decision, reason, status, duration and correlation ID. Dashboard metrics and timelines are derived from these rows rather than hardcoded.
