---
doc_id: staff-runbook-security-incident-intake
source_uri: "synthetic://staff-runbooks/security-incident-intake"
source_group_id: staff-runbook-security-incident-intake
title: Security Incident Intake and Containment
---
# Security Incident Intake and Containment

This synthetic staff procedure covers fictional intake of suspected security incidents. It is restricted to trained responders and does not replace public vulnerability reporting guidance. A public support agent should acknowledge a report, avoid validating exploit details, and transfer it through the approved security channel without copying sensitive artifacts into the general ticket.

Treat reports of exposed credentials, unexpected privileged access, suspected data disclosure, or unauthorized changes as urgent. Record a UTC timestamp, affected service, reporter contact route, safe callback window, and non-sensitive request or event identifier. Do not request passwords, full tokens, private keys, or customer datasets. If a secret appears in an attachment, restrict the case immediately and request approved secure handling; do not reproduce the value in notes or chat.

The security duty lead acknowledges a high-confidence report within 15 minutes during coverage and pages the incident commander if no responder accepts in 10 minutes. The responder preserves relevant log references and system snapshots using the evidence procedure, noting who collected each item and when. Containment actions must be reversible where feasible and approved by the service owner, except where the incident commander authorizes immediate isolation to prevent ongoing harm.

For suspected credential exposure, security determines scope and coordinates revocation with the owning service. Support staff must not rotate customer credentials themselves or tell a customer to disable controls without a verified mitigation plan. For possible personal-data exposure, notify the privacy lead immediately; legal notification timelines are handled by that team and must not be improvised in a support reply.

Only the incident communications owner sends status updates, using confirmed facts and a scheduled next update time. Do not speculate about attacker identity, affected records, or recovery. At closure, the security lead documents confirmed impact, containment, follow-up owner, and evidence retention category in the restricted system. A 5-business-day review checks whether access was limited, escalation timers were met, and customer communications matched approved facts.
