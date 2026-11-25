---
doc_id: staff-runbook-benchmark-key-rotation
source_uri: "synthetic://staff-runbooks/benchmark-key-rotation"
source_group_id: staff-runbook-benchmark-key-rotation
title: Internal Benchmark Credential Rotation
---
# Internal Benchmark Credential Rotation

This synthetic internal procedure covers fictional credentials used by staff benchmark jobs. The process is not a way for customers to obtain test access. Public requests for benchmark credentials are routed to documented public examples and must not reveal internal key names, owners, or rotation windows.

The benchmark owner opens a change at least 5 business days before the quarterly rotation. Identify each job by service name and secret-manager reference, not by copying the credential into the ticket. Confirm a named maintainer, consuming environment, last-used timestamp, permitted scope, and rollback contact. If a key has unknown ownership or unexpected use, treat it as a potential exposure and notify security immediately instead of waiting for the scheduled window.

A designated operator creates a replacement credential in the approved secret manager with the narrowest benchmark-only permissions. A second operator checks scope and expiry before the job is updated. Never place values in source control, build logs, chat, shell history, or test reports. Deploy the new reference to staging first, run three representative benchmark jobs, and verify that results are written to the expected internal dataset without including credentials in output.

For production rotation, update one worker pool at a time and observe at least 15 minutes of successful runs before continuing. Keep the prior credential valid for no more than 30 minutes after all consumers confirm the replacement. Revoke it immediately if telemetry shows use from an unrecognized job or region. If a scheduled run fails, pause further rollout, restore the last known-good secret reference only when security approves, and open an incident; do not extend old credentials by default.

The owner verifies that the old credential is revoked, all job references point to the replacement, and access logs show only expected consumers. Record the secret version identifiers, change approvals, test run IDs, and completion time, never secret values. Close within one business day after the final audit. A monthly orphan scan flags unused benchmark identities after 45 days, while the quarterly access review confirms each retained identity still has a named owner and documented purpose.
