---
doc_id: staff-runbook-data-deletion-exception
source_uri: "synthetic://staff-runbooks/data-deletion-exception"
source_group_id: staff-runbook-data-deletion-exception
title: Data Deletion Exception and Verification
---
# Data Deletion Exception and Verification

This synthetic staff-only runbook covers fictional exceptions to routine customer data deletion. It is not a way to retrieve or retain another tenant's data. Public users should use the documented deletion controls and receive confirmation only after the system records completion.

A deletion exception may be considered only when a verified legal hold, active security investigation, or documented recovery requirement prevents immediate removal. The requester must identify the organization, data category, affected time range, case reference, and requested hold duration. Legal holds are approved only by legal; security preservation is approved by the incident commander and privacy lead. Support staff cannot create an exception based on a verbal request or a vague concern about future debugging.

Before approval, the data owner maps the request to storage systems and explains why a narrower scope or shorter period will not meet the need. Any exception must specify a review date no more than 30 days away, named approvers, access restrictions, and a removal plan. Data outside the approved scope remains subject to ordinary deletion. If the system cannot separate held records safely, pause the operation and ask privacy engineering for a design review rather than retaining a full account export.

The operator records the hold identifier in the restricted control plane, verifies that only the approved dataset is affected, and asks a second reviewer to confirm scope. A hold must not be implemented by copying information to an unmanaged location. Access is limited to named investigators and logged. At each review date, the requesting authority confirms whether the hold remains valid; absence of renewal means the exception expires and deletion proceeds.

After release, the data owner runs the standard deletion job and checks completion across primary storage, replicas, and supported derived stores. The audit record contains job IDs, scope, approvals, and timestamps, not the deleted content. If verification fails, restrict access and open a privacy incident within one business day. Quarterly review samples 12 exceptions for valid authority, timely renewal, least privilege, and deletion evidence.
