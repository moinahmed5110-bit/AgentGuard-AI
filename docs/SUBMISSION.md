# Submission checklist

- Title: AgentGuard AI
- Tagline: Autonomous Intelligence. Authorized Actions.
- Category: 1 — Best Real-World Agent Security Use Case
- Repository: https://github.com/moinahmed5110-bit/AgentGuard-AI
- Description: Enterprise operations assistant with an Intent-to-Action Firewall that routes protected tool calls through the official AgntID runtime before execution, records sanitized authorization receipts, and proves denied operations have no side effects.
- Use case: operations analyst summarizing reports and managing internal drafts without unrestricted access to employee records, confidential finance reports, messaging or deletion.
- Differentiation: typed registry, separated provider/application receipt fields, measured authorization timeline, verified execution state, evidence export.
- Architecture: docs/ARCHITECTURE.md
- Security model: docs/SECURITY_MODEL.md
- Demo script: docs/DEMO_SCRIPT.md
- Test results: docs/TEST_REPORT.md
- Live integration evidence: docs/AGNTID_INTEGRATION.md
- Setup: README.md
- Evidence: audit JSON/CSV export, live runtime observations in docs/TEST_REPORT.md, and the target-state finding in docs/SECURITY_FINDING.md (runtime 2.0.0, SDK 0.2.0, 7 tools, genuine allow/deny/error execution-flow receipts, zero outbox side effects, restricted-record prevention).
- Demo video tooling: scripts/build_demo_video.py and docs/DEMO_VIDEO.md; 2:51 Zira narration and bundled ffmpeg.
- Known limitations: the portal had no Operations/Add Server UI, so MCP registration used container-level `/config/mcp-servers.yaml` editing plus `Sync Policies Now`; the portal Reporting page showed no forwarded events during the session, so local execution-flow receipts are the primary evidence; no formal security guarantee or compliance claim.

Do not submit forms or publish videos without explicit authorization.
