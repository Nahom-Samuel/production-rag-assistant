---
doc_id: staff-runbook-incident-severity-matrix
source_uri: "synthetic://staff-runbooks/incident-severity-matrix"
source_group_id: staff-runbook-incident-severity-matrix
title: Incident Severity Classification Matrix
---
# Incident Severity Classification Matrix

This synthetic staff-only matrix provides fictional classification rules for support exercises. It is an internal operational aid, not a public status statement or an availability guarantee. Customer-facing staff should describe confirmed impact and the next update, never internal incident counts, staffing assignments, or a speculative recovery time.

Classify Sev-1 when a production control plane is unavailable across at least two regions, multiple unrelated tenants report the same critical failure, or incident response confirms an active risk to confidentiality or integrity. A single high-value account does not independently meet Sev-1. Classify Sev-2 when a core production workflow is broadly impaired in one region or a confirmed defect blocks a major feature without a safe workaround. Sev-3 is a limited impairment with a tested workaround; Sev-4 includes documentation questions, isolated cosmetic defects, and requests for enhancements.

Collect four facts before assigning a final level: affected endpoints or workflows, number and type of impacted tenants, start time in UTC, and whether retries or a workaround restore service. For suspected security events, do not request credentials, tokens, or raw personal data in a ticket. Preserve only a request ID and relevant timestamp, then use the restricted security intake. If evidence is incomplete but a severe impact is plausible, mark the case “provisional high” and ask the duty lead to review within 15 minutes.

The incident lead can raise severity at any time. Lowering a level requires two independent checks: a service owner confirms the impact has narrowed, and the lead records the supporting telemetry window. Never rewrite the first assessment; append a correction with author, timestamp, and rationale. Similar reports are linked to one incident only after the owner confirms a common cause, so separate incidents do not disappear into an assumed cluster.

During an active event, the communications owner posts an internal update every 30 minutes for Sev-1 and every 60 minutes for Sev-2. Each note states verified impact, current mitigation, unknowns, owner, and next review time. Do not publish a root cause until engineering validates it. Close only after recovery checks pass for 30 continuous minutes and the incident lead accepts the handoff. The next business day, hold a review for any Sev-1 or repeated Sev-2; assign corrective actions with due dates and track them until verified complete.
