# Skill description budget

The `tools/skill_budget.py` tool measures the fixed context cost of frontmatter `description` fields per session. It is read-only: measure before editing.

## CI enforcement

The `v1-guard` pull-request workflow applies an aggregate limit of 2,500
description characters to the bundled `skills/` directory. The limit covers
all packaged skills together, not each skill separately. The check uses
`--strict --max-total 2500`; totals above 2,500 or any other warning fail the
check. Exactly 2,500 characters is within the limit. The measurement covers
frontmatter descriptions, not the full skill files or the host-loaded context
of a particular session.

No exclusions or waivers are currently configured; any change to the cap
requires explicit repository-owner approval with before/after aggregate totals
and a rationale.

## Run

Paths below are relative to the kit repo root; `--root` selects the repo to measure and defaults to the current directory.

```
python3 tools/skill_budget.py --root <repo-root>                 # scan host paths, or bundled skills/ when neither exists
python3 tools/skill_budget.py --root <repo-root> --top 10        # only the 10 largest skills per directory
python3 tools/skill_budget.py --root <repo-root> --dir skills    # another skill directory; repeatable
python3 tools/skill_budget.py --root <repo-root> --json          # machine-readable output
python3 -I tools/skill_budget.py --root <repo-root> --dir skills --max-total 2500 --strict  # CI check
```

Each skill directory can contain skill folders directly or group them in nested directories, as the bundled `skills` directory does. Discovery stops at each `SKILL.md`; symlinked skill folders are measured, but symlinked groups are not traversed.

By default it warns with exit 0; `--strict` exits 1 on warnings (name/folder mismatch, missing `description`, unreadable SKILL.md, no skills found, or totals exceeding `--max-total`). Every warning gives a next step. `--max-total` defaults to 0, which disables the total limit; `--strict` without a positive `--max-total` does not enforce a character ceiling. Exit 2 means `--root` is not a directory. Token counts use characters / 4, not a model tokenizer.

## Reading the output

- Each directory reports skill count, total description characters, estimated tokens, folder/name mismatches, then skills in descending description length.
- Both skill directories may contain the same skill through symlinks or copies. Adding their totals can double-count; actual loading depends on which sources the session uses.
- Run before and after editing descriptions; record both measurements in the commit message.

## Measurement limits

- Only `description` is measured, not `name` or other fields added by the skill loader.
- The built-in frontmatter parser uses no YAML dependency and supports double-quoted, single-quoted, plain, and `>`/`|` block scalars. Other formats may introduce small errors.
