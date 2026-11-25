---
doc_id: staff-runbook-account-takeover-escalation
source_uri: "synthetic://staff-runbooks/account-takeover-escalation"
source_group_id: staff-runbook-account-takeover-escalation
title: Suspected Enterprise Account Takeover Escalation
---
# Suspected Enterprise Account Takeover Escalation

This synthetic staff runbook gives fictional steps for suspected enterprise account takeover. It is not an identity-verification shortcut, and support staff must not disclose account contacts, billing details, or recovery factors to an unverified requester. Use only the approved identity workflow and restricted security queue.

Indicators include an administrator reporting an unrecognized owner change, simultaneous unusual sign-ins, unexpected API activity, or a sudden change to recovery contacts. A single failed login does not prove compromise. Ask for the organization identifier and approximate event time, but do not ask the reporter to paste a token, password, recovery code, or full IP history into a public ticket. Preserve the case number and request ID for the security responder.

The identity operations lead acknowledges a high-confidence report within 15 minutes. The responder checks authorized audit sources and confirms the affected organization before recommending containment. Depending on evidence, the incident commander may freeze administrative changes or suspend sessions. Any action that could interrupt a customer workload requires the incident commander and service owner to agree on scope, unless active misuse makes delay unsafe. Record the decision and review time.

Recovery requires independent verification through two previously registered channels or an established enterprise contract contact confirmed by the account owner. A new email address supplied only in the open ticket cannot be treated as proof. Do not transfer ownership or change payment methods during an active investigation. If the established contact is unavailable, the case remains pending while identity operations follows the documented fallback process.

Once control is restored, the security responder coordinates session invalidation, credential rotation where indicated, and review of privileged changes since the earliest suspicious event. The account owner communicates the verified timeline and practical next steps without sharing internal detection signals. Close only after the customer confirms access and the incident commander accepts remaining risk. A monthly review checks response times, verification evidence, containment approvals, and whether any personal data was unnecessarily copied into the case.
