---
name: harness-project-to-tickets
description: Draft Harness tickets from an approved project spec. Return drafts and dependencies without publishing.
---

# Draft Harness tickets

Accept only a current project binding that matches readback and the intended
caller. Require the current decision basis, work scope and dependencies.
Verify current approval of the exact spec revision under Harness Implement's
H5 gate. Return a blocker if approval is missing, stale, revoked, or cannot
be verified, or if inputs or the binding do not match.

Reuse compatible tickets. Draft only missing slices with a target, acceptance
check, actual dependencies and references to the decision and spec revisions.
Return a changed split to the caller for H6.

Return drafts inline unless a separate grant allows storing them at the
selected destination. Do not write to a tracker, dispatch work or apply
changes. Harness Implement owns publication under H7.
