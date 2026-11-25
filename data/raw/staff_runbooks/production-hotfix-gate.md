---
doc_id: staff-runbook-production-hotfix-gate
source_uri: "synthetic://staff-runbooks/production-hotfix-gate"
source_group_id: staff-runbook-production-hotfix-gate
title: Emergency Production Hotfix Approval Gate
---
# Emergency Production Hotfix Approval Gate

This synthetic internal workflow covers fictional emergency production hotfix approvals. It is not a customer-accessible deployment mechanism. Public support may report that engineering is investigating a defect, but must not promise a release date or reveal private deployment controls.

An emergency change is eligible only when an active incident is Sev-1 or Sev-2, a tested configuration rollback cannot restore service, and the proposed code change is smaller than the normal release scope. The service owner opens a change linked to the incident and includes impact, suspected cause, affected versions, patch diff summary, test evidence, deployment plan, and rollback condition. “Urgent” by itself is not a severity.

Approval requires the service owner, an independent engineer, and the release manager. A change to authentication, authorization, customer data handling, or cryptographic behavior also requires security review. During active exploitation, the incident commander may authorize containment before all reviewers respond but must record the reason and obtain retrospective review within 2 hours. No one may approve their own code change or bypass a failing required test without a documented incident-commander exception.

The release operator builds from a pinned, reviewed revision using the standard pipeline. Verify artifact signature and target environment before rollout. Start with one low-risk slice representing no more than 10 percent of traffic; observe error rate, p95 latency, and health checks for 20 minutes. Continue only if all remain within the incident's agreed guardrails. Stop and roll back if errors increase by 50 percent over baseline for 5 minutes or if the patch causes a new data-integrity signal.

After deployment, the incident lead confirms recovery through customer-visible checks and records the exact artifact identifier. The team creates a follow-up review within 2 business days to replace temporary mitigations with a normal release where appropriate. Audit records include approvers, timestamps, tests, rollout slices, and rollback outcome. Weekly review flags emergency changes that lacked evidence, used repeated exceptions, or did not complete the follow-up review.
