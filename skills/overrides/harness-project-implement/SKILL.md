---
name: harness-project-implement
description: Apply one authorized Harness effect for an assigned ticket. Return its receipt or blocker without closing work.
---

# Apply one Harness effect

Accept only a current execution binding that matches readback and the assigned
caller. Require
`DispatchReady` from Harness Implement, the exact effect and target, current
assignment ID and epoch, expected target revision, applicable selection and
live effect grant (H8). Registration or a draft is not authority.

Use the caller's write boundary. Send only if the destination enforces the
current grant, assignment and revision, or policy permits a non-atomic send
and an authorized supervisor confirms this exact send in real time (H9).
Stop before sending if the route, prerequisites or authority cannot be
verified. Do not substitute a different effect.

If a required check fails and no send occurred, return an in-session `Blocked`
response to Harness Implement. Include the failed check, available evidence,
that no send occurred, and who owns the next step. Do not emit a v1 `result`.

Send at most once for the authorized attempt. After a send, return the observed
`Denied`, `Applied` or `Unknown` to Harness Implement with the effect ID and any
receipt or authoritative reconciliation reference. If evidence is missing,
report the gap and preserve the attempt checkpoint. Do not replay an uncertain
send, coordinate other tickets, merge or close work. The caller reconciles
`Unknown` and escalates unresolved outcomes at H13. The caller verifies the
result and owns closure at H17.
