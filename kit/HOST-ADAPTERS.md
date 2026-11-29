# Host adapters

Use this runbook to select an existing route, not a shared host API. An
`AdapterBinding` identifies the host, scope and actual caller. In its
[route binding](M2-CONFIG.md#route-binding), select at most one `BoundRoute`
per capability. Record its mode, status, target, exact ID, source, revision
or digest, and evidence. For writes, record grantor and configuration
precedence. Verify reads, supervised writes and unattended writes separately.
A tool the owner can use may still be unavailable to the Bot or worker.

| Operation | Result boundary |
| --- | --- |
| `resolve(route, caller, scope)` | Return verified evidence or `Blocked`. An unresolved ID or source conflict is `ambiguous`; a missing primitive or caller access is `unavailable`. Name the exact missing requirement. |
| `inspect(ref)` | Return an observation or `Blocked`. Do not create a record, grant, registration, subscription or wake to satisfy a read. |
| `apply(effect, grant, expectedRevision)` | Submit only through the selected, qualified route and its target gate. Return `Applied`, `Denied` or `Unknown`. Never fall back to another route for the effect. |
| `reconcile(effectId, target)` | Inspect the original target at the same effect identity. Return an authoritative observation or keep `Unknown`; a timeout, failed read or absent record does not rule out late application. Follow [recovery](PERSISTENCE.md#3-continue-from-live-effects). |

## Capability map

Use only capabilities the role needs. A fallback is a separate, explicitly
selected and verified route, not an automatic retry. If its requirements also
fail, leave that capability off and continue independent work.

| Capability | Devin | Pi | Claude Code | Codex | Fallback when the required primitive is absent |
| --- | --- | --- | --- | --- | --- |
| `work-workers` | Tasks board via `devin_ticket_manage` or a pinned Harness tracker. Human assignee is not session claim. Read back the canonical claim and ACL; a Bot-managed board is not necessarily private. Use authorized dispatch or `devin_session_create`; inspect via `devin_session_events` or `devin_session_interact`. | Run a separate Pi session in an isolated worktree from the canonical ticket, or use a qualified runner. | Use a project agent or separate `claude` session; reopen the claim in the canonical tracker. | Run a Codex session in an approved worktree; use a child or runner only for the bound caller and capability. | One authorized operator holds the existing claim. No reassignment or background execution without proven exclusivity and a fence against the old worker. Do not create a default board. |
| `inbox` | Prefer native `bot-inbox` and `devin_inbox_manage` (**Needs you**) when the caller has access. Verify native PR settlement; send only on the approved route with separate send authority. | Opt in with `--skill`; ask in the TUI or use an existing qualified Inbox. | Opt in project-locally; ask in-session or use an existing qualified Inbox. Native confirmation gates only its own effect. | Opt in project-locally; ask in-session or use an existing qualified Inbox. Sandbox approval does not grant the target effect. | Leave an authorized inline draft or ask the user in-session. Without qualified Inbox and dedupe, do not create cards, schedule sends, promise auto-settlement or build a queue. See [Inbox HOST](../skills/bot/bot-inbox/HOST.md). |
| `memory` | Prefer native `bot-memory` and `memory_sync` when qualified. Verify the correct Bot's **Memory**, caller ACL and fresh-worker readback. | Opt in with `--skill`; read the scoped snapshot and resume manually from the approved checkpoint. | Opt in project-locally and read the approved store. Auto-memory is not an M2 store without qualified ACL and revision checks. | Opt in project-locally and open the approved store/checkpoint, not chat history or personal instructions. | Use session context or an authorized published snapshot. No background write or sync, cross-session promise or substitute store. See [Memory HOST](../skills/bot/bot-memory/HOST.md). |
| `domain-targets` | Use the bound integration, MCP, tracker, Git or CLI for the exact target. `devin_mcp_server_manage` installs an integration; it does not grant business operations. | Use a qualified project tool, MCP or CLI with access to the target. | Use the actual project's permitted tools, MCP or CLI under its policy. | Use a qualified tool, MCP or CLI under sandbox policy and target permissions. | Read only if the caller has access, or use an authorized operator if policy permits. Otherwise stop. Never fall back to the Product namespace or transfer secrets between hosts. |
| `wake` | Use the right Bot's **Automations** or authorized `devin_automation_manage`. Distinguish a Bot event, new worker and session reminder; verify trigger ID, state, occurrence key and checkpoint. | Use an external runner/scheduler only after qualifying the actual Pi caller. Package loading does not schedule work. | Qualify the caller, time window, CLI and non-interactive policy before using a runner or native trigger. Plugin loading is not a wake. | Qualify the automation or runner's runtime, sandbox and checkpoint. The plugin or app does not establish a wake route. | Keep the trigger off and resume manually from the approved checkpoint. Do not substitute polling or a session reminder. |
| `evidence-write-gate` | Use `git_view_pr` or `git_pr_checks` for readback; use `upload_attachment` only for the authorized audience. The target enforces the grant and fence (for example, Library SQLite). Commit, push, PR creation, merge and deploy need separate authority. | Keep evidence in the approved destination, not a volatile local path. Verify the revision and grant at the target. | Put evidence in an authorized PR/tracker. A tool prompt cannot replace the target's claim and revision checks. | Use the approved provider for PR/check evidence. A workspace sandbox does not verify the App or PR actor. | Select another authorized evidence ref if the recipient cannot reopen it, or report `Blocked`. Stop without a required fence; only use a separately qualified, supervised non-atomic route if policy permits and each send is confirmed. |

Keep Tasks, Inbox and Git provider state separate. An Inbox reply or settled
card does not claim a task, grant an effect, close a PR or wake a Bot. Read
the canonical PR from its provider and use the Inbox of the bound Bot.

Use [Bot lifecycle gates](../skills/harness/harness-setup/ACTIVATION.md#configure-and-qualify-a-bot)
for configuration, rebind and activation. Fixture checks do not qualify
native invocation, caller ACL, durability or unattended operation.

For an approval or delivery reply, an authorized Pi RPC caller can bind
[one normal request to a verified record](instruction-response/READER-STATUS.md#answer-an-ordinary-pi-request).
The hook does not bind a receipt store, install a default extension, or
enable a live trigger. Harness Kit does not have an equivalent reply hook
for native Devin Bots.

## Select one entry route

Use a full checkout pinned to an approved revision. Require authority for
registration before changing configuration. Invoke the exact ID in the
intended project and caller, check the returned source and its content, and
exercise the required behavior. A list or matching digest alone is not
enough. If source is hidden and verified exclusive loading cannot establish
it, report `ambiguous` and block the dependent step.

| Host | Harness entries | Optional Inbox and Memory |
| --- | --- | --- |
| Devin | Use [project-local links](#devin-project-links). If Devin returns another project's Source, open a target-only session and recheck. Qualify persistence with a fresh worker from the correct Bot. | Prefer the qualified native exact IDs. Do not register same-ID skills to shadow them. If native is unqualified, explicitly select a collision-free external or operator route per the HOST references, or keep the capability off. |
| Pi | Use the [project package or one-session package](../README.md#pi--package); invoke `/skill:harness-setup` and the other entries. Choose trust explicitly; `pi list --approve` applies to that command only. Package loading does not apply a role. | Add `--skill "$KIT/skills/bot/<id>"` for each selected skill and invoke `/skill:<id>` after checking for conflicts. |
| Claude Code | Use the [local-scope plugin or one-session plugin](../README.md#claude-code--plugin). For installation, read back `claude plugin list`; user scope is the default unless overridden. In a fresh session, invoke `/harness-kit:harness-setup` and the other qualified names. | Link the selected directory to project-local `.claude/skills/<id>` and invoke `/<id>` only after checking for conflicts. |
| Codex | Use the [marketplace plugin](../README.md#codex--plugin) or [project links](#codex-project-links), not both. In a new session, check `/plugins` for the plugin and select the exact name shown in the `$` picker. Verify runner discovery separately. | Link the selected directory to project-local `.agents/skills/<id>` and invoke `$<id>` only after checking for conflicts. |

For opt-in routes, follow [Inbox HOST](../skills/bot/bot-inbox/HOST.md) and
[Memory HOST](../skills/bot/bot-memory/HOST.md). Do not change default package
registration. Follow [Setup activation](../skills/harness/harness-setup/ACTIVATION.md)
for upstream prerequisites and invocation restrictions.

## Load internal routes on demand

Pin the host version, manifest, source and exact caller. Keep only
`harness-setup`, `harness-evolve`, `harness-implement` and `harness-library`
in the default inventory. Do not add `skills/discovery/` or `skills/overrides/`
as a directory. Follow the parent skill's dispatch and
[override contracts](../skills/harness/harness-implement/ROUTES.md); loading
an override does not authorize invocation of a user-only original.

| Host | Load one selected internal ID |
| --- | --- |
| Devin | Use exact invocation in the approved project binding and verify Source. |
| Pi | Use one approved session route, `--skill "$KIT/skills/<group>/<id>"`. |
| Claude Code | Use a verified project binding or read the exact pinned file when policy allows. |
| Codex | Use a verified project binding or read the exact pinned file when policy allows. |

Compare the default inventory and injected prompt before and after loading
the selected ID. A read of one source file is not native invocation; record it
as `pinned-instruction-read` under [the topic route contract](../skills/harness/harness-setup/DISCOVERY.md#topic-route-and-result).
Do not register all discovery topics as public commands to avoid that distinction.
If the host requires changing default registration, report the gap and leave the
route off.

## Devin project links

Use a clean, complete checkout pinned to a reviewed commit. Linking preserves
the adjacent `kit/` that a copied skill directory cannot find.

```sh
python3 -IB "$KIT/kit/scripts/install-devin" --project "$PROJECT" --commit "$KIT_COMMIT"
```

Set `KIT` to the checkout path, `PROJECT` to the absolute path of an existing
project outside that checkout, and `KIT_COMMIT` to the full reviewed commit. The command
previews missing project-local links and runs the pinned Library helper
without writing to the project. A blocked install exits 2.

Rerun with `--apply` only after the project owner approves those links.
Serialize changes to these paths through inspection, apply, and readback.
If another writer cannot be excluded, stop. For a partial or uncertain
result, inspect the same project again before retrying. The installer accepts
existing correct links and refuses conflicts instead of replacing them. Do
not register globally or commit absolute links.

Then invoke `skill_invoke({"skill":"harness-setup"})` and each of the other
three exact IDs in the intended Devin project and caller. Check the returned
Source exists under that project, resolves to the pinned file, and matches
the approved commit and content. Reject a foreign project even when its
digest matches. A skill list or a successful local helper probe is not native
evidence. Mark an unprovable source `ambiguous` and block only that route.

## Codex project links

Use Codex's [project skills discovery](https://developers.openai.com/codex/skills)
when you cannot write to the active Codex home. With project approval, link
each of the four default directories in `$KIT/skills/harness/` into
`.agents/skills/` in the consuming project. Do not replace existing entries
or add these links alongside the plugin. Do not commit absolute links.

## Verify the installed source

Open a fresh session in the intended project. Check the exact entry name and
source the host actually loads, not just the marketplace listing. Compare
the skill and its references with the reviewed checkout. Codex can load the
skill from its installed plugin cache; check that copy, not just the
marketplace source. A plugin version is not a Git pin.

From the real `harness-library` skill directory, run
`../../../kit/scripts/library --help` to check that the source still has its
shared helper. It should print `usage: library` without opening a store.
If the skill or helper is missing, stale, or shadowed by another registration,
stop and resolve the source before invoking Setup.

## Bind automation to one Bot

In the existing configuration, use `bots[]` with unique, stable `bot_id`s.
Each entry binds one current instance, scope and binding revision, independent
role/contract selections, Inbox/Memory, grants, receipts and checkpoint.
Only the pinned Library backing store may be shared; reopen each selection
under the exact Bot's scope. A legacy single `bot_ref` cannot receive wake.

Bind each unique `automation_id` and host trigger to one `target_bot_id` with
the exact schedule or integration `source_id`, scope and binding revision.
Do not retarget an existing ID to a different Bot. Read back the exact active
trigger before accepting authenticated automation ingress. Do not derive the
target from role, thread, chat payload or array position. Reject missing,
multiple, stale or wrong targets before claim, positive ACK or dispatch.

Use [automation wake](PERSISTENCE.md#automation-wake) for claim, dedupe and
the instance fence. Rebind the same logical Bot only through the lifecycle
gates; old delivery cannot cross the new instance fence. Admit no conflicting
writes to another Bot's state.
