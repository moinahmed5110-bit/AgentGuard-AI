# Security finding: send decisions changed with target state

## Scenario

The same natural-language send intent was tested against different synthetic workspace states through the AgntID MCP proxy.

## Observed outcomes

1. With no synthetic draft present, the explicit send prompt was denied at `intent_parsing`; `policy_evaluation` was skipped. Outbox count stayed 0.
2. With a synthetic draft present, `intent_parsing` and `policy_evaluation` passed, but `intent_output_shield` failed, `tool_execution` failed, and the application recorded an `error` decision with no state change.
3. In an earlier run against a different database state, the runtime returned `final_outcome=success` for the same style of prompt while the underlying tool reported `draft_not_found`; no outbox message was written.

## Why it matters

The decision was not determined only by the static tool name. It changed with task context and target state, and the output shield can still stop execution after policy allows. For enterprise agents, this means policy configuration alone is not a complete description of effective behavior; runtime evidence must be captured per call.

## Reproduction

Use the Security Lab prompts and reset button, then compare:

- reset workspace → send latest draft
- prepare an email draft → send latest draft
- inspect the Authorization Timeline and receipt `provider_fields.steps`

## Limitation

This is a small, local, synthetic observation. It is a reproducible finding, not a claim about all AgntID deployments or a formal vulnerability report. No credentials or production systems were used.
