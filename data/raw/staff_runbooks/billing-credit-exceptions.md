---
doc_id: staff-runbook-billing-credit-exceptions
source_uri: "synthetic://staff-runbooks/billing-credit-exceptions"
source_group_id: staff-runbook-billing-credit-exceptions
title: Billing Credit Exception Review
---
# Billing Credit Exception Review

This synthetic staff runbook defines fictional review steps for billing exceptions. These internal amounts, approval groups, and review frequencies are not customer-facing policy. Public agents should confirm receipt of a billing question, avoid promising a credit, and route invoice-specific decisions to billing operations.

A case qualifies for exception review only when standard invoice correction or published service-credit handling does not address a documented platform-caused impact. The agent links the invoice, account identifier, incident or change reference, disputed line item, and relevant dates. Attach only the minimum financial data necessary and use the restricted billing queue. Never request full payment-card details, bank credentials, or an unredacted statement in support chat.

For fictional training thresholds, billing operations can recommend a one-time adjustment up to 750 units of the account's billing currency. A billing supervisor may approve up to 2,000 after validating the service record and checking credits from the prior 90 days. Larger amounts, recurring waivers, or exceptions spanning multiple legal entities require the billing manager plus finance controller. A request involving a tax treatment change also requires tax operations. Approvals must be recorded before an adjustment is entered; urgency does not remove a required second review.

The reviewer matches customer legal entity, invoice number, currency, and subscription period across the order system and invoice. If any field differs, stop and ask the account owner to resolve the mismatch. Never convert currencies using an approximate rate; finance supplies the ledger rate for the invoice date. Related requests may not be split across multiple tickets to avoid an approval band, and a previously denied request requires new evidence rather than a new label.

After approval, an operator applies the adjustment with a reason code, approver IDs, source case, amount, and expiry where applicable. A second person verifies the resulting ledger entry within one business day. The customer receives a plain-language explanation of the outcome, not internal thresholds or deliberations. Monthly reconciliation samples 25 exceptions and escalates duplicate adjustments, missing dual review, inconsistent currency, or unexplained manual edits to the finance controller.
