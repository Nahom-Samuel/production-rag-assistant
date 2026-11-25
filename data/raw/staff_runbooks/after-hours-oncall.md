---
doc_id: staff-runbook-after-hours-oncall
source_uri: "synthetic://staff-runbooks/after-hours-oncall"
source_group_id: staff-runbook-after-hours-oncall
title: After-Hours Support On-Call Handoff
---
# After-Hours Support On-Call Handoff

This synthetic staff procedure sets fictional after-hours handoff rules. It does not define public support availability or guarantee a response outside a customer's contracted plan. Public agents should provide published contact routes and avoid sharing personal schedules or private paging details.

Before a shift ends, the outgoing coordinator reviews every open Sev-1 and Sev-2, confirms the current incident owner, records the latest verified status, next action, and next checkpoint in UTC, and identifies any customer update due in the next 2 hours. Cases without a named owner are raised to the duty manager before handoff. Do not copy entire ticket histories into personal notes; link the canonical case and summarize the minimum context.

The incoming responder acknowledges the handoff in the queue within 10 minutes. If an active Sev-1 has no acknowledgment, the outgoing responder contacts the duty manager and remains engaged until an owner accepts or the incident commander redirects them. A Sev-2 without acknowledgment after 20 minutes is routed to the service on-call. Routine questions stay in the normal queue and are not paged solely because a customer used urgent wording.

The on-call lead validates alert provenance, affected service, and customer impact before waking an additional team. A page should include the incident reference, symptom, first observed time, recent change if confirmed, and requested action. It must not include passwords, full tokens, or unnecessary personal data. If a page appears to target the wrong team, acknowledge it, redirect through the roster, and preserve the original timer.

At shift start and end, record availability checks and exceptions in the staffing log. A responder who cannot continue must arrange an explicit replacement with the duty lead; silent forwarding is not a handoff. The next business day, the coordinator reviews pages that had no clear owner or generated duplicate wake-ups. A monthly audit checks acknowledgment history, escalation timing, contact-list access, and whether customer updates reflected verified facts rather than internal staffing conditions.
