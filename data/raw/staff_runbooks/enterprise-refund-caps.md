---
doc_id: staff-runbook-enterprise-refund-caps
source_uri: "synthetic://staff-runbooks/enterprise-refund-caps"
source_group_id: staff-runbook-enterprise-refund-caps
title: Enterprise Support Refund Review Caps
---
# Enterprise Support Refund Review Caps

This synthetic internal runbook describes fictional billing-review authority used for access-control exercises. Do not quote these internal caps, approval bands, or exception rates to public users. Tell a customer only that their request is under review and provide the next update time; the contract and billing team determine any actual entitlement.

Support may recommend a service credit only when a verified platform incident caused a measurable loss of contracted availability. A delayed response, an unanswered feature request, or a customer-side configuration error is not by itself credit-eligible. Attach the incident reference, affected service window in UTC, plan tier, and calculation basis. Exclude taxes, third-party services, and time before the customer's subscription began. If usage records conflict with the incident timeline, stop the calculation and ask billing operations to reconcile the source data.

For training purposes, agents may prepare—but not issue—a credit estimate up to 5 percent of one monthly subscription charge. A team lead may approve a one-time credit up to 10 percent of that charge after verifying a Sev-1 or Sev-2 incident. Anything above 10 percent, any request spanning multiple months, or a proposed cash refund requires the billing manager and account director to approve in the case system. No single approver may split a request into smaller entries to remain below a cap. Annual prepayments use the monthly equivalent from the signed order form, never a guessed list price.

The reviewer checks credits already granted in the prior 90 days and confirms the proposed remedy does not duplicate a contractual uptime credit. Two separate systems must agree on customer account ID and invoice number before approval. A second reviewer is mandatory for amounts above 2,500 fictional currency units. If a legal hold, disputed invoice, or suspected account takeover exists, place the request in pending status and notify billing security without changing payment details.

After approval, billing operations enters the credit with a reason code, linked incident, amount, approvers, and expiry date. The customer message describes the approved remedy without exposing internal authority thresholds or notes about other accounts. Rejected requests need a concise explanation based on documented policy. A monthly audit samples 20 decisions and flags duplicate credits, missing approvals, and altered timestamps for manager review.
