---
name: automation-discovery
description: Draft one exact Bot target for a schedule or allowed integration event.
---

# Automation discovery

Start with the [proposal entry guard](../../../kit/PROPOSAL-ENTRY.md). A
concrete question goes direct. Follow the [topic route and result contract](../../harness/harness-setup/DISCOVERY.md#topic-route-and-result)
for pass two under `coordination-discovery`. Return findings and intent inline, without writes.

**Core question:** What recurring work warrants an automation, and which Bot owns it?

- Compare the manual baseline with a supported schedule or allowed integration
  source. Verify support through a read-only source. Record observed trigger
  state separately from proposed state. Do not create or enable a trigger to
  verify the proposal. Chat, @mentions, and Inbox replies are never wake
  triggers, nor are Bot messages or manual pilots.
- Draft exactly one `target_bot_id` per automation only after verifying the
  explicitly selected Bot, its binding and scope. There is no default Bot, role
  match, chat match or fan-out. Separate proposed state from observed state.
  Proposed state covers the automation identity, trigger, actor and
  [occurrence-key rule](../../../kit/PERSISTENCE.md#automation-wake). Observed
  state covers the current binding, scope and any
  configured trigger. If the automation is not configured, say so. Record how to
  compute the occurrence key, not an occurrence ID that has not happened. If
  automation remains a candidate and selection or binding is missing, ambiguous
  or mismatched, return a blocker without a draft.
- The authorized future runner must verify the active trigger and exact
  binding. It must atomically commit the occurrence claim, durable uniqueness
  record and resumable pending state together before ACK. For a replay, it must
  read the committed record for the same mapping before acknowledging it. It must
  not dispatch the replayed occurrence again. Name who owns failures and which
  authorized operator can stop the trigger. State the operator's stop path:
  disable and read back the exact trigger, fence or drain work, then reconcile
  in-flight effects at their original targets. Discovery performs none of these
  actions.
- Recommend the manual process when it is the better fit. When automation is
  the better fit and the Bot binding is verified, return an inline proposal to
  configure the trigger disabled, plus verification conditions. Do not
  configure, enable, claim, ACK or dispatch.
