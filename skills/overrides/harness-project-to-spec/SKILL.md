---
name: harness-project-to-spec
description: Draft a missing Harness spec from a settled project decision. Return a draft, not approval.
---

# Draft a Harness spec

Accept only a current project binding that matches readback and the intended
caller. Require
`DesignReady`, the pinned decision and basis, affected and protected scope,
and acceptance checks. Return a blocker if the binding or inputs do not match.

Reuse a compatible spec. Otherwise draft the missing spec: problem, target
behavior, design choices, protected scope and checks at agreed interfaces.
Return material choices to the caller instead of changing the decision.

A reused or newly drafted spec is not approval. Return the exact spec revision,
its reference if available, and any open questions. Return new drafts inline
unless a separate grant allows storing them at the selected destination.
The caller checks approval under Harness Implement's H5 gate. Do not approve,
publish, invoke ticket drafting or apply changes.
