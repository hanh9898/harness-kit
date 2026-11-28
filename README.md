# Harness Kit

Harness Kit gives agents four skills for setting up, maintaining, and retrieving
resources for a project's development workflow. It includes a
[read-only catalog CLI](kit/README.md#look-something-up). The kit does not
include an execution service or a tracker.

## Install for your harness

Start at your project root with Git, Python 3, and your chosen harness. For a
first trial, use an empty disposable project. Run the blocks in the same shell
and directory; stop if a step fails. Clone to a new sibling checkout:

```sh
PROJECT=$(pwd -P) &&
  git clone https://github.com/hanh9898/harness-kit.git ../harness-kit &&
  KIT=$(git -C ../harness-kit rev-parse --show-toplevel) &&
  git -C "$KIT" switch --detach &&
  KIT_COMMIT=$(git -C "$KIT" rev-parse HEAD) &&
  printf 'Review: https://github.com/hanh9898/harness-kit/commit/%s\n' "$KIT_COMMIT"
```

Review that exact commit before installing or running Kit code. Check that the
checkout is still at the reviewed commit and has no local changes:

```sh
test "$(git -C "$KIT" rev-parse HEAD)" = "$KIT_COMMIT" &&
  KIT_STATUS=$(git -C "$KIT" status --porcelain) &&
  test -z "$KIT_STATUS"
```

Choose one route below and approve its stated scope before any registration.
Keep the full checkout: a standalone skill installer such as `npx skills add`
can report success while leaving out the shared `kit/` helpers. These routes
register the four default Harness skills, not upstream prerequisites or the
optional Inbox and Memory skills. They do not set up a Bot or tracker or grant
effects. Installation alone is not [B8 qualification](docs/harness-v1.md).

### Devin: project-local links

Devin reads [project skills](https://docs.devin.ai/cli/extensibility/skills/overview#where-skills-live)
from `.devin/skills/`. Use the link helper so the skills keep access to the
complete checkout. Preview without writing to the project:

```sh
python3 -IB "$KIT/kit/scripts/install-devin" --project "$PROJECT" --commit "$KIT_COMMIT"
```

Only after the project owner approves the listed links, apply them:

```sh
python3 -IB "$KIT/kit/scripts/install-devin" --project "$PROJECT" --commit "$KIT_COMMIT" --apply
```

Open a Devin session for the consuming project, invoke `harness-setup` by exact
ID, and verify its Source. See [Devin project links](kit/HOST-ADAPTERS.md#devin-project-links).

<a id="codex--plugin"></a>

### Codex: plugin

Use the [Codex plugin marketplace](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli)
with the local checkout. This writes to the active Codex home (normally
`~/.codex`), not just this project. After approving that scope, run:

```sh
codex plugin marketplace add "$KIT" &&
  codex plugin add harness-kit@harness-kit
```

Start a new Codex session and select `harness-kit:harness-setup` in the `$`
picker. Verify the installed source against the reviewed checkout. If only
project registration is approved, use [Codex project links](kit/HOST-ADAPTERS.md#codex-project-links)
instead.

<a id="claude-code--plugin"></a>

### Claude Code: plugin

Use the [Claude Code plugin marketplace](https://code.claude.com/docs/en/plugins)
with local scope on **both** commands. This enables the plugin for you in this
project via `.claude/settings.local.json`. Claude Code loads this local plugin
from the checkout, so keep it in place at the reviewed commit. The declaration
contains a machine-local path; don't commit it.

```sh
claude plugin marketplace add "$KIT" --scope local &&
  claude plugin install harness-kit@harness-kit --scope local
```

In a new session, use `/harness-kit:harness-setup` and verify its source.
For one session without registration, use `claude --plugin-dir "$KIT"` instead.

<a id="pi--package"></a>

### Pi: package

Use a [Pi project package](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/packages.md).
The `-l` flag writes a package reference to `.pi/settings.json`; the
checkout must stay at that location and revision.

```sh
pi install "$KIT" -l
```

Review the project's trust prompt before loading project packages. In Pi, use
`/skill:harness-setup` and verify that its source is in the pinned checkout.
For one session without registration, use `pi -e "$KIT"` instead.

See [source verification](kit/HOST-ADAPTERS.md#verify-the-installed-source)
before running Setup on any harness.

## Try it without an agent host

From the root of a complete checkout, run this command with Python 3:

```sh
python3 -IB kit/scripts/kit show project-instructions
```

The command prints the supplied project-instructions piece. It does not install
skills, open a Library store, or write to the checkout. For more local exercises,
see [draft a spec and tickets](examples/devin-prepare/README.md),
[check an Evolve prepare handoff](examples/evolve-handoff-fixture/README.md),
[save and read a Library fixture](examples/library-read-fixture/README.md), and
[inspect two disabled Bot setups](examples/bot-first-run/README.md).

## Choose a skill

Use the [task-to-skill navigation map](docs/task-navigation.md) to connect a
goal with its skill, target profile, terminology, and next documents.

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

Run these checks from the root of the checkout. Install pytest and the pinned
Markdown parser dependency with:

```sh
python3 -m pip install pytest -r requirements-markdown-links.txt
```

```sh
python3 -I tools/check_boundary.py --strict
python3 tools/check_kit.py --dir kit
python3 -I tools/skill_budget.py --root . --dir skills --max-total 2500 --strict
python3 -I tools/check_markdown_links.py
python3 -m pytest -q -p no:cacheprovider
```

The Markdown check validates fragments in Markdown targets and a directory's
`README.md`; fragments on non-Markdown files are intentionally skipped.
Reported source lines identify the containing Markdown block, not the exact
position of wrapped links.

See the [CLI contract](kit/CLI.md) for documented command flags, exit codes,
output streams, write capability and error next steps.
See [Troubleshooting by symptom](docs/troubleshooting.md) for project/source,
host-route, helper-path and Library-read symptoms, with links to their owners.
See [Contributing](CONTRIBUTING.md) for the development environment, checks,
and pull-request gate.

The [B8 evidence and pilot runbook](docs/harness-v1.md) separate local and
fixture results from unqualified native routes. The
[architecture package](docs/architecture/harness-v1-stage-2a-index.md)
links the locked design and diagrams.
