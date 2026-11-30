---
name: state-continuation-discovery
description: Identify authoritative records, safe handoff references and resume checks.
---

# State and continuation discovery

Start with the [proposal entry guard](../../../kit/PROPOSAL-ENTRY.md). A
concrete question goes direct. Follow the [topic route and result contract](../../harness/harness-setup/DISCOVERY.md#topic-route-and-result)
for pass one. Return findings and intent inline, without writes.

**Core question:** Where can the next run recover its current state?

- Identify the owner of each authoritative decision, checkpoint, and effect record. Return each source's exact revision or effect identity. Verify access in the receiving scope before calling a reference resumable. A transcript is not a durability substitute.
- Separate applied, verified, blocked, and unknown work. Return the source references. Name the authorized next actor, action, and trigger. Name any access or persistence limit. If evidence does not establish an owner, actor, trigger, or store, mark it unknown. If access in the receiving scope is unverified, mark the reference unverified and hold the dependent resume step. Do not write the checkpoint here.
