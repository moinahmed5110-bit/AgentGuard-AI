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

## Trust boundaries and limitations

Retrieved documents are untrusted data. The deterministic planner is not an authority. This prototype does not implement human approval, formal compliance, production identity management or hardening beyond the controls above. Provider policy configuration lives in the AgntID portal and was not verifiable in this environment.
