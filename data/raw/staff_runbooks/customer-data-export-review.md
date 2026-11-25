---
doc_id: staff-runbook-customer-data-export-review
source_uri: "synthetic://staff-runbooks/customer-data-export-review"
source_group_id: staff-runbook-customer-data-export-review
title: Customer Data Export Request Review
---
# Customer Data Export Request Review

This synthetic staff-only procedure describes fictional review for exceptional customer data exports. It does not grant a public user access to another tenant's information or override a documented product feature. Public users receive instructions only for the self-service export paths available to their own authorized account.

The intake owner confirms the requester is an authorized organization administrator using the account verification workflow. Record organization ID, requested dataset categories, date range, business purpose, destination method, and retention period. Do not accept identity documents, access tokens, or data samples through ordinary support channels. Requests naming another tenant, an employee's private account, or an unverified legal entity are rejected and referred to the privacy team.

The data owner maps requested categories to the approved export catalog and excludes authentication secrets, internal telemetry, other tenants' identifiers, and records outside the approved purpose. A standard export is limited to 90 days of records. A wider range requires the privacy lead and service owner to approve necessity and retention. Any request involving regulated data, deletion holds, or an active investigation pauses until privacy and legal confirm handling.

Before generation, a second reviewer checks tenant scope, filters, file format, and destination. Use the managed export service; do not run ad hoc database queries or copy data to a personal device. Encrypt the package using the approved transfer service, set a 72-hour expiry, and send the retrieval notice only to the verified administrator. The notification includes file size, expiry, and a support contact, but never a reusable access secret.

The operator confirms delivery and scheduled deletion, then removes working copies from temporary storage within 24 hours. Record export job ID, approvers, dataset categories, and deletion confirmation in the restricted audit log. If scope is uncertain or the package contains unexpected fields, stop delivery, revoke the link, and notify the privacy lead. Monthly review samples 10 exports for correct authorization, minimized scope, timely expiration, and complete audit evidence.
