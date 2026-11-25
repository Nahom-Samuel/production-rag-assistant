---
doc_id: staff-runbook-escalation-sla
source_uri: "synthetic://staff-runbooks/escalation-sla"
source_group_id: staff-runbook-escalation-sla
title: Internal Escalation Service Levels
---
# Internal Escalation Service Levels

This synthetic staff procedure defines queue targets for the support team; every time and threshold below is fictional training policy, not a customer commitment. Public-facing agents may explain published support-plan terms, but must not disclose internal staffing targets or queue forecasts. Use the account's contracted support plan when communicating an external response expectation.

At intake, assign a severity from observed customer impact, not from account size or the customer's requested label. Sev-1 means a confirmed production outage affecting multiple tenants or a credible active data-integrity event. Sev-2 means a major feature is unavailable with no practical workaround. Sev-3 covers degraded behavior with a workaround, and Sev-4 covers how-to questions and cosmetic defects. Record the affected service, first observed time in UTC, scope, workaround, and one reproducible request identifier before routing.

For internal triage, acknowledge Sev-1 within 10 minutes, Sev-2 within 45 minutes, Sev-3 within 4 business hours, and Sev-4 within 1 business day. The on-call incident lead owns Sev-1 until an engineering owner explicitly accepts the handoff. Escalate an unacknowledged Sev-1 at the 10-minute mark to the duty manager; after another 10 minutes, page the incident commander. Sev-2 goes to the product on-call after 45 minutes without an owner. These are queue-control timers, not promises to customers.

The queue coordinator reviews open high-severity cases every 30 minutes during staffed coverage and every 2 hours overnight. When a case changes severity, preserve the original assessment and add a timestamped reason; do not reset elapsed time to improve a dashboard. If impact is unclear, begin at the higher plausible severity and ask the incident lead to confirm within 20 minutes. Never infer severity solely from a VIP flag.

Before closing an escalation, verify that the customer received a factual status update, the next action has an owner, and any workaround has been tested against the reported scenario. A Sev-1 remains open until the incident lead confirms service recovery and communications are handed to the account owner. Record response and handoff times in the case timeline. Supervisors review a weekly sample of 12 cases for correct classification, honest timer history, and clear ownership; findings go into the training tracker, not into public replies.
