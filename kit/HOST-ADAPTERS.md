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

## Select one entry route

Use a full checkout pinned to an approved revision. Require authority for
registration before changing configuration. Invoke the exact ID in the
intended project and caller, check the returned source and its content, and
exercise the required behavior. A list or matching digest alone is not
enough. If source is hidden and verified exclusive loading cannot establish
it, report `ambiguous` and block the dependent step.

| Host | Harness entries | Optional Inbox and Memory |
| --- | --- | --- |
| Devin | Use [project links](#project-links) and invoke the exact ID. If Devin returns another project's Source, open a target-only session and recheck. Qualify persistence with a fresh worker from the correct Bot. | Prefer the qualified native exact IDs. Do not register same-ID skills to shadow them. If native is unqualified, explicitly select a collision-free external or operator route per the HOST references, or keep the capability off. |
| Pi | Choose [project links](#project-links) or a [package](#plugin-and-package-alternatives). Review project trust separately and invoke `/skill:harness-setup` and the other entries. Use `/reload` or a clean session after a source change. | Add `--skill "$KIT/skills/bot/<id>"` for each selected skill and invoke `/skill:<id>` after checking for conflicts. |
| Claude Code | Choose [project links](#project-links) or the [plugin](#plugin-and-package-alternatives). Start a fresh session; use `/harness-setup` for links and the plugin-qualified name for the plugin. | Link the selected directory to project-local `.claude/skills/<id>` and invoke `/<id>` only after checking for conflicts. |
| Codex | Choose [project links](#project-links) or the [plugin](#plugin-and-package-alternatives). In a new session, use `/skills` or the `$` picker, then invoke `$harness-setup` and the other entries. Verify runner discovery separately. | Link the selected directory to project-local `.agents/skills/<id>` and invoke `$<id>` only after checking for conflicts. |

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

<a id="devin-project-links"></a>

## Project links

Use a clean, complete checkout pinned to a reviewed commit. Linking preserves
the adjacent `kit/` that a copied skill directory cannot find.

```sh
python3 -IB "$KIT/kit/scripts/install-project" --host "$HOST" --project "$PROJECT" --commit "$KIT_COMMIT"
```

Set `KIT` to the checkout path, `PROJECT` to the absolute path of an existing
project outside that checkout, `KIT_COMMIT` to the full reviewed commit, and
`HOST` to a value from the [host table](../README.md#install-in-a-project).
The command previews missing project-local links and runs the pinned Library
helper without writing to the project. A blocked install exits 2. The earlier
`install-devin` command still selects Devin links without `--host`.

Rerun with `--apply` only after the project owner approves those links.
Serialize changes to these paths through inspection, apply, and readback.
If another writer cannot be excluded, stop. For a partial or uncertain
result, inspect the same project again before retrying. The installer accepts
existing correct links and refuses conflicts instead of replacing them. Do
not register globally or commit absolute links.

In a fresh session, invoke the four exact IDs using the host's syntax (for
Devin, use `skill_invoke({"skill":"harness-setup"})` and the other exact IDs).
Check that the loaded source is the project link or its resolved path in the
pinned checkout and matches the approved commit and content. Reject a foreign
project even when its digest matches. In Devin, require the returned Source to
be under the consuming project. A skill list or a local helper probe does
not prove invocation. Mark an unprovable source `ambiguous` and block only
that route.

## Plugin and package alternatives

Use these only with separate approval for the stated scope. Start with the
same reviewed, clean checkout as above. Do not mix a package or plugin with
project links for the same host.

| Host | Command and scope |
| --- | --- |
| Codex | From the Kit root, run `codex plugin marketplace add "$PWD"`, then `codex plugin add harness-kit@harness-kit`. These write to the active Codex home, not just the project. Check `/plugins` in a new session. See the [marketplace guide](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli). |
| Claude Code | From the project, run `claude --plugin-dir "$KIT"` for one session and use `/harness-kit:harness-setup`. For a persistent marketplace install, check both the marketplace and plugin scope before writing; the plugin install defaults to user scope. See the [plugin guide](https://code.claude.com/docs/en/plugins). |
| Pi | From the project, run `pi -e "$KIT"` for one session or `pi install "$KIT" -l` to write a local package declaration. Confirm the source and resolve project trust before loading. See the [Pi package guide](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/packages.md). |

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
