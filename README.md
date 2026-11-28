# Harness Kit

Harness Kit gives agents four skills for setting up, maintaining, and retrieving
resources for a project's development workflow. It includes a
[read-only catalog CLI](kit/README.md#look-something-up). The kit does not
include an execution service or a tracker.

<a id="devin-project-local-links"></a>

## Install in a project

Start at the root of your project with Git, Python 3, and filesystem symlink
support. For a first trial, use an empty disposable project. Run these blocks
in the same shell and stop if a step fails. First, clone to a new sibling
`../harness-kit` directory and print the exact commit to review:

```sh
PROJECT=$(pwd -P) &&
  git clone https://github.com/hanh9898/harness-kit.git ../harness-kit &&
  git -C ../harness-kit switch --detach &&
  KIT_COMMIT=$(git -C ../harness-kit rev-parse HEAD) &&
  printf 'Review: https://github.com/hanh9898/harness-kit/commit/%s\n' "$KIT_COMMIT"
```

Review that commit before running any Kit code. Choose the host explicitly:

| Host | `HOST` | Project skill directory | Setup invocation |
| --- | --- | --- | --- |
| [Devin](kit/HOST-ADAPTERS.md#devin-project-links) | `devin` | `.devin/skills/` | Exact ID `harness-setup` |
| [Codex](https://developers.openai.com/codex/skills) | `codex` | `.agents/skills/` | Select `harness-setup` in the `$` picker |
| [Claude Code](https://code.claude.com/docs/en/skills) | `claude-code` | `.claude/skills/` | `/harness-setup` |
| [Pi](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) | `pi` | `.pi/skills/` | `/skill:harness-setup` |

Set `HOST` once, using the value from the table, and preview without writing
to your project:

```sh
HOST=devin
python3 -IB "$PROJECT/../harness-kit/kit/scripts/install-project" --host "$HOST" --project "$PROJECT" --commit "$KIT_COMMIT"
```

Only after the project owner approves the listed links, apply them:

```sh
python3 -IB "$PROJECT/../harness-kit/kit/scripts/install-project" --host "$HOST" --project "$PROJECT" --commit "$KIT_COMMIT" --apply
```

This links only the four default Harness skills. It does not install upstream
or optional Bot skills, configure a Bot or tracker, or grant effects. Open a
fresh session in the project and check that the exact skill resolves to the
reviewed checkout before using it. Use the qualified name if the host shows
one, such as `harness-kit:harness-setup` in Codex. Installation is not
[native workflow qualification](docs/harness-v1.md#host--skill--risk).

The skills follow the [Agent Skills format](https://agentskills.io/specification)
but use a shared `kit/` outside each skill directory. Keep the checkout intact:
standalone installs such as `npx skills add` can report success while omitting
that shared directory, even when the agent directory contains symlinks.

See [project links](kit/HOST-ADAPTERS.md#project-links) for existing checkouts,
conflicts, and source verification. Use [plugin or package routes](kit/HOST-ADAPTERS.md#plugin-and-package-alternatives)
only instead of project links, not alongside them.

## Try it without an agent host

From the root of a complete checkout, run this command with Python 3:

```sh
python3 -IB kit/scripts/kit show project-instructions
```

The command prints the supplied project-instructions piece. It does not install
skills, open a Library store, or write to the checkout. For more local exercises,
see [draft a spec and tickets](examples/devin-prepare/README.md) and
[inspect two disabled Bot setups](examples/bot-first-run/README.md).

## Choose a skill

For a repository request, start with the `repo-only` profile in an
interactive session unless the current mode is already known. Use
`bot-only` for work bound to a Bot without a repository, or `repo-and-bot`
when both targets are in scope. See the [profile and mode examples](kit/M2-CONFIG.md#target-profile-examples).

| Default entry | Use it to |
| --- | --- |
| [harness-setup](skills/harness/harness-setup/SKILL.md) | Design an initial project workflow and verify an approved setup. |
| [harness-evolve](skills/harness/harness-evolve/SKILL.md) | Diagnose or change an existing workflow without repeating setup. |
| [harness-implement](skills/harness/harness-implement/SKILL.md) | Draft work, publish to a verified Harness tracker, or execute a canonical ticket. Each action has its own gates. |
| [harness-library](skills/harness/harness-library/SKILL.md) | Find supplied pieces or work with saved resources in an approved store. |

Setup checks for the [required upstream skills](skills/harness/harness-setup/ACTIVATION.md#install-required-upstream-skills).
It installs a missing prerequisite only with permission and never through a
machine-wide install. Inbox and Memory are
[opt-in](kit/HOST-ADAPTERS.md#select-one-entry-route). Setup loads discovery
topics as needed through exact native invocation or a clearly recorded
`pinned-instruction-read` from the same pinned checkout. Use a project override
only after its route is verified; do not add discovery or override directories
to the default inventory.

A draft needs no tracker write. Publishing needs a separate grant at the
Harness destination; never use a product tracker as a fallback. Execution
needs a canonical ticket, a verified route, and authority at the effect target.

## Check the source

Run these checks from the root of the checkout. Install pytest in your
Python environment first.

```sh
python3 -I tools/check_boundary.py --strict
python3 tools/check_kit.py --dir kit
python3 tools/skill_budget.py
python3 -m pytest -q -p no:cacheprovider
```

The [B8 evidence and pilot runbook](docs/harness-v1.md) separate local and
fixture results from unqualified native routes. The
[architecture package](docs/architecture/harness-v1-stage-2a-index.md)
links the locked design and diagrams.
