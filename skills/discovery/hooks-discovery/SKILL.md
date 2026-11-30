---
name: hooks-discovery
description: Assess hook events, local checks, effects and stop paths.
---

# Hooks discovery

Start with the [proposal entry guard](../../../kit/PROPOSAL-ENTRY.md). A
concrete question goes direct. Follow the [topic route and result contract](../../harness/harness-setup/DISCOVERY.md#topic-route-and-result)
for pass two under `coordination-discovery`. Return findings and intent inline, without writes.

**Core question:** What should run at which host event?

- Name the host version, event, and payload fields. Cite the host contract
  and authorized read-only evidence for the target scope. Mark target behavior
  as unknown when the evidence does not establish it. Do not configure or fire
  a hook during discovery.
- Compare a proposed hook with the existing CI or manual check. Separate a
  local check from a hook that writes or notifies. Record whether the hook can
  block the triggering action and how much latency it adds. Record what happens
  when delivery repeats or the hook fails. For each write or notification,
  name the destination, effect, and required authority.
- For a proposed hook, return expected and rejected events and the effect
  boundary. Say how to stop new runs. Say how to undo or reconcile an effect
  the hook already caused.
- If the evidence supports using no hook, explain why the existing check or
  manual path meets the need. A recommendation to use no hook is not a scope
  exclusion or a deferral. If missing evidence could change the choice,
  return a blocker.
