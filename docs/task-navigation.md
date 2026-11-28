# Task-to-skill navigation

Choose the entry that matches the work, then use its linked references for the
specific route. A target profile describes scope, not permission; see the
[target profile examples](../kit/M2-CONFIG.md#target-profile-examples).

| If you want to… | Start with | Target profile | Related docs and terms |
| --- | --- | --- | --- |
| Design or resume a project's Harness workflow | [harness-setup](../skills/harness/harness-setup/SKILL.md) | `repo-only` for a clear repository request; select another profile only when the requested target requires it. | [Setup checklist](../skills/harness/harness-setup/CHECKLIST.md), [host entry routes](../kit/HOST-ADAPTERS.md#select-one-entry-route), [Harness glossary](../GLOSSARY.md) |
| Diagnose or improve an existing workflow | [harness-evolve](../skills/harness/harness-evolve/SKILL.md) | Match the affected target; repository-only work stays `repo-only`. | [Evolve handoff fixture](../examples/evolve-handoff-fixture/README.md), [team responsibilities](../kit/team-workflow/TEAM.md), [task workflow](../kit/team-workflow/TASKS.md), [Harness glossary](../GLOSSARY.md) |
| Draft work, publish it, or execute a canonical ticket | [harness-implement](../skills/harness/harness-implement/SKILL.md) | Choose the profile for the actual destination(s); `repo-and-bot` is for work that changes both. | [Route catalog and project overrides](../skills/harness/harness-implement/ROUTES.md), [work contract](../skills/harness/harness-implement/WORK.md), [execution methods](../skills/harness/harness-implement/EXECUTION.md), [target profile examples](../kit/M2-CONFIG.md#target-profile-examples) |
| Find a supplied kit piece, rule, pattern, or role template | [harness-library](../skills/harness/harness-library/SKILL.md) or the read-only [`kit show` CLI](../kit/README.md#look-something-up) | `repo-only` is enough for supplied catalog reads; no Library store is needed. | [Catalog vocabulary](../kit/README.md#vocabulary), [CLI contract](../kit/CLI.md), [Harness glossary](../GLOSSARY.md) |
| Read or change a saved Library resource | [harness-library](../skills/harness/harness-library/SKILL.md) | Match the selected store's target. Reads, writes, adoption, and execution retain separate gates. | [Read and verify](../skills/harness/harness-library/READ.md), [write and reconcile](../skills/harness/harness-library/WRITE.md), [Library operations](../kit/LIBRARY.md#configured-store-reads), [guarded writes](../kit/LIBRARY.md#guarded-writes), [Library fixture](../examples/library-read-fixture/README.md) |
| Work with a Bot's Inbox or Memory | Opt-in [bot-inbox](../skills/bot/bot-inbox/SKILL.md) or [bot-memory](../skills/bot/bot-memory/SKILL.md); these are not default entries. | Use `bot-only` when only the Bot is in scope, or `repo-and-bot` only when both targets are in scope. | [Host capability and opt-in routes](../kit/HOST-ADAPTERS.md#capability-map), [Inbox host route](../skills/bot/bot-inbox/HOST.md), [Harness glossary](../GLOSSARY.md) |

The `repo-only`, `bot-only`, and `repo-and-bot` profiles select target scope;
they do not grant authority or imply a runtime mode. Discovery topics are
loaded by Setup as needed, and project overrides are used only after their
routes are verified; neither is a default entry. See the [profile and mode
examples](../kit/M2-CONFIG.md#target-profile-examples) and [Implement route
catalog](../skills/harness/harness-implement/ROUTES.md).
