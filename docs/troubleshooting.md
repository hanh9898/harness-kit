# Troubleshooting by symptom

Use this page for source, host-route, helper-path and Library-read symptoms.
The checks below are read-only; they do not authorize changing host
registration or store state. For other operation failures, follow the
[existing failure-classification guidance](../kit/TOOL-OPERATIONS.md#classify-before-repair)
instead of repeating general error handling here.

## The skill is running in the wrong project or from the wrong source

**Symptom:** The expected skill name appears, but its loaded source belongs to
another project, checkout or revision.

**Read-only checks**

- Confirm the active project and scope in the host match the intended target.
- In the active session, inspect the exact entry ID and the source the host
  actually loaded. Compare the resolved file and its referenced files with the
  reviewed checkout and revision. A registry listing or matching digest alone
  does not prove the source belongs to this project.

**Fix or stop:** Use the already-authorized route for the intended project,
then verify the source in a fresh session. If the source is hidden or cannot
be proven exclusive, treat it as ambiguous and stop dependent work; do not add
a same-ID skill to shadow another source.

**Owners:** [Select one entry route](../kit/HOST-ADAPTERS.md#select-one-entry-route),
[verify the installed source](../kit/HOST-ADAPTERS.md#verify-the-installed-source),
and the [host installation routes](../README.md#install-for-your-harness).

## The host has not loaded the intended route

**Symptom:** The skill or route is not available through the expected host
invocation, or a route change is visible in configuration but not in the
current session.

**Read-only checks**

- Identify the host, version, target scope and exact entry ID; check the
  host-specific invocation and route status in its existing configuration.
- Distinguish a registered package or marketplace listing from a route the
  current session actually loads. Confirm the active source using the host's
  source-verification procedure.

**Fix or stop:** Use one route already approved for that host and target. If
the route requires a fresh session, verify it there. If registration or its
scope is missing or uncertain, stop and follow the existing host owner
procedure; do not install, register or edit configuration as a diagnostic.

**Owners:** [Select one entry route](../kit/HOST-ADAPTERS.md#select-one-entry-route),
[host installation routes](../README.md#install-for-your-harness), and
[Setup activation](../skills/harness/harness-setup/ACTIVATION.md).

## The loaded skill's shared helper is missing or mismatched

**Symptom:** A skill is found, but its shared `kit/` helper is absent from the
complete installation, resolves outside it, is stale, or does not match the
reviewed helper.

**Read-only checks**

- Verify the exact source the host loads. For Codex, this can be the installed
  plugin cache; inspect that copy and compare the loaded skill and references
  with the reviewed checkout rather than assuming the cache itself is a Git
  checkout.
- From that loaded source's `harness-library` directory, check that the
  documented relative path `../../../kit/scripts/library` resolves within the
  same complete installation and that the helper matches the reviewed
  checkout.
  The host source-verification procedure has a `--help` probe that does not
  open a store.

**Fix or stop:** Do not invoke the skill while its helper is missing, stale,
outside the complete loaded installation, or mismatched with the reviewed
helper. Have the authorized host owner restore or update the approved
installation so its loaded skill and helper match the reviewed checkout, then
verify the actual source again. Do not copy, relink or replace helpers as a
diagnostic.

**Owners:** [Verify the installed source](../kit/HOST-ADAPTERS.md#verify-the-installed-source)
and the [complete-checkout installation guidance](../README.md#install-for-your-harness).

## The configured Library store is missing, unreadable or the wrong identity

**Symptom:** A configured store path or symlink target is absent, cannot be
read safely, or does not match the authorized store binding.

**Read-only checks**

- Check whether the binding is explicitly `unconfigured` or names a store.
  For a configured store, compare its authorized owner, scope, canonical
  target and continuity evidence; inspect the target and symlink without
  substituting another path.
- For a configured store, put `--require-existing-store` before `search`,
  `selection` or `selection-history`. Without it, `search` can return
  catalog-only results for a missing path instead of a missing-store error.
- Use the Library state table to distinguish `missing`, `unreadable`,
  `wrong-identity` and `ready`. Catalog-only output is provenance, not saved
  content or effective selection.

**Fix or stop:** Only an explicitly unconfigured store permits raw catalog
inspection, and that is not a substitute for Library state. For a configured
store in any non-ready state, stop the dependent read. Recover the original
binding or obtain an owner-authorized rebind before retrying; do not create a
replacement store or fall back to another path.

**Owner:** [Configured store reads](../kit/LIBRARY.md#configured-store-reads).

## The environment cannot uphold the read constraints

**Symptom:** The Library CLI refuses to read because the host cannot enforce
the no-write boundary, or the store is not in a supported read state.

**Read-only checks**

- Check the exact CLI diagnostic and the host's OS, architecture and
  Landlock ABI against the Library read requirements.
- Rely only on the guarded CLI's result to establish that the configured
  target is a regular SQLite file in rollback-journal mode. If it cannot
  establish that safely, do not open the live store with another SQLite
  client to test it.

**Fix or stop:** Continue only on a supported Linux x86-64 or ARM64 host with
Landlock ABI 3 or later and a store that satisfies the read contract. If the
host or store cannot meet that contract, stop the dependent read. Do not
checkpoint the store, change permissions, or bypass the guard.

**Owner:** [Configured store reads](../kit/LIBRARY.md#configured-store-reads).

For exact command flags and output contracts, use the
[CLI reference](../kit/CLI.md); it owns CLI-specific error messages and next
steps.
