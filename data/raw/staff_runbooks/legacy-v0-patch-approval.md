---
doc_id: staff-runbook-legacy-v0-patch-approval
source_uri: "synthetic://staff-runbooks/legacy-v0-patch-approval"
source_group_id: staff-runbook-legacy-v0-patch-approval
title: Legacy v0.x Enterprise Patch Approval
---
# Legacy v0.x Enterprise Patch Approval

This fictional staff-only workflow governs exceptional maintenance for a legacy v0.x enterprise deployment. It does not imply that old releases are generally supported. Public users should be directed to the published support matrix and migration documentation; internal exception history and customer-specific commitments remain restricted.

Open a patch request only when the account owner documents a reproducible security or data-loss issue, the customer cannot safely move to a supported release within the incident window, and the requested change is narrowly scoped. Record the exact package version, deployment environment, reproduction steps using synthetic data, current workaround, and requested deadline. Requests for new features, broad dependency upgrades, or customer-specific forks are rejected or routed to the migration program.

The legacy maintainer first checks whether the defect exists on a supported branch and whether an existing fix can be backported without changing public interfaces. A patch must include a regression test, compatibility notes, and a rollback artifact. Two maintainers review the change; the security lead joins for any change touching authentication, parsing, or request routing. The patch lead may approve up to one isolated defect fix per account per quarter. More than one fix or any release with a schema change requires the engineering director and support director.

Builds are produced from a clean, pinned source revision in the release pipeline. Operators sign the artifact, record its digest, and validate it against the stated runtime matrix. Do not email binaries, embed credentials, or apply an unreviewed patch directly in production. The customer receives an authenticated download location, installation notes, expiry or replacement guidance, and a rollback plan through the account owner.

After deployment, the customer confirms the regression is resolved and the account owner records the exact artifact version and date. The patch remains eligible for support only for 30 days unless the migration lead sets a documented extension. Any new failure opens a separate case rather than silently modifying the artifact. Quarterly review checks exception counts, unsupported-version exposure, test evidence, approvals, and progress toward supported releases; public replies cite only the public lifecycle policy.
