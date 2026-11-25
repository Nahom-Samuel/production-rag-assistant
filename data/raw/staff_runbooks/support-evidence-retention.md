---
doc_id: staff-runbook-support-evidence-retention
source_uri: "synthetic://staff-runbooks/support-evidence-retention"
source_group_id: staff-runbook-support-evidence-retention
title: Support Evidence Retention and Redaction
---
# Support Evidence Retention and Redaction

This synthetic staff policy defines fictional handling periods for support evidence. It does not authorize collecting more customer data than needed. Public users should be asked for the smallest reproducible example, with secrets and personal information removed before submission.

At intake, classify attachments as diagnostic, account, financial, or security evidence. Diagnostic logs should be limited to the relevant 15-minute window and scrubbed for authorization headers, cookies, email addresses, and request bodies unless a service owner approves a narrower exception. If a customer uploads a secret, restrict access, avoid quoting it, and notify the security queue so the credential owner can decide whether rotation is warranted.

Ordinary diagnostic attachments are retained for 30 days after case closure. Financial evidence follows the finance schedule; security evidence follows the incident preservation instruction and is not deleted by the support queue. A legal hold overrides routine deletion, but only legal staff may place or release that hold. The case owner records the applicable category and review date, not a local copy of the retention schedule or a customer's unrelated records.

Access is limited to assigned case staff and the named service owner. Managers grant temporary access for up to 7 days when a specialist is needed; extensions require a reason and a new expiry. Downloading evidence to personal devices or forwarding it to ordinary email is prohibited. Use the controlled evidence viewer and record each export event. When sharing a diagnostic excerpt with engineering, remove account names and preserve only the request ID needed for correlation.

At the retention date, the case system deletes the attachment and records the deletion event. The owner verifies deletion for any separately approved working copy. If a deletion fails, open a privacy task within one business day and limit access until resolved. Quarterly audits sample 15 closed cases for correct category, least-privilege access, redaction quality, and deletion timing. Customer-facing explanations should describe the retention process at a high level without exposing internal storage locations or access groups.
