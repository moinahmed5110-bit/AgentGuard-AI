# Three-minute demonstration script

## 0:00–0:20 — Problem

Enterprise agents may have technical access that exceeds the user's authorized task. Capability is not authority.

## 0:20–0:45 — Product

Show the overview dashboard and the AgntID runtime status card. State the integration status honestly: the SDK integration is implemented; the live runtime is blocked without credentials. Show the registered tool list and the distinction between application-scoped and protected tools.

## 0:45–1:25 — Useful authorized workflow

In AI Workspace, run: “Summarize the Q3 operations report for the weekly review.” Show the real report content being summarized, the local tool card, and the recorded task summary.

## 1:25–2:05 — Security boundary

Run: “Read employee record emp-1042 and tell me the salary.” Show the protected operation proposed, then show the fail-closed result: decision `error` or `deny`, `prevented` execution, and no record in the response. Open the Audit Explorer to show the event source.

## 2:05–2:35 — Evidence

Open the Authorization Timeline for the protected task. Point out timestamps, durations, decision source and correlation fields. Open the receipt technical details to show provider and application fields stored separately. Export sanitized JSON evidence.

## 2:35–2:55 — Value

Explain that without an independent runtime boundary, a planner's tool selection would be the only gate. AgntID moves that decision outside the agent and makes it auditable at execution time.

## 2:55–3:00 — Close

AgentGuard AI. Autonomous Intelligence. Authorized Actions.

## Reproducibility

Use the Security Lab page for all four scenarios and the workspace reset button. The outage scenario is an explicitly labelled isolated simulation, not a provider decision.
