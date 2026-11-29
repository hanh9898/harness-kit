# Read and verify reusable resources

Identify the relevant authorized store, owner and scope. Personal, project
and shared scopes are distinct, even when they refer to the same catalog.
Confirm the actual consumer and distribution/revision, not the invoking
checkout by default. Follow the [configured store read boundary](../../../kit/LIBRARY.md#configured-store-reads):
check the authorized binding and continuity, not just file existence.
Report missing, unreadable and wrong-identity separately; block the dependent
read until the original binding is recovered or an authorized rebind is
verified. Only confirmed unconfigured scopes may read raw catalog provenance;
do not create a store or report effective selection for those scopes.
Library reads of existing stores reject WAL stores and hosts that cannot
enforce a no-write SQLite open. Report the blocker. Do not checkpoint the
store, change its permissions or reopen it as immutable.

Resolve the skill's real directory; `library` and `kit` below mean the
executables in `<skill-dir>/../../../kit/scripts/`, not assumed PATH entries.
Resolve `<pinned-catalog>` to the absolute `kit/` directory at the consumer's
verified distribution revision. Pass `--kit-dir <pinned-catalog>` to Library
commands that read supplied core resources, even when the bundle is the
verified pin. If you cannot verify the [pin](../../../kit/LIBRARY.md#pin-the-consumer-catalog),
stop mixed search and supplied core reads. Do not retry with the bundled catalog.
Exact saved-resource reads need only the verified store.

For a verified binding, use `library --store <selected-path> --require-existing-store search <term> --kit-dir <pinned-catalog>`:
text matching is literal, not semantic. Narrow queries on truncation. Search
covers the core catalog and selected store, not optional methods. Open only
useful candidates via `kit --dir <pinned-catalog> show <id>` for core resources or
`library --store <selected-path> show <id>` for saved resources. Check the
supplied hit's retrieval path against the pin first. Pass the same `--dir`
to targeted lists where useful. The group index classifies resources, not
discovery nodes. Raw kit output is provenance, not current selection evidence.

For an explicitly enabled [verification method pack](../../../kit/LIBRARY.md#optional-verification-method-pack),
confirm the consumer's pack pin as well as its core and store binding. Pass
only confirmed static facts or user needs to `pack-discover`; do not guess
required facts or treat literal core matches as pack results. Offer neutral
names from `matches`, individually or under the scenario names in `groups`.
Ask which exact ID to open. Use
`library --store <selected-path> --pack-binding <verified-binding> pack-show <method-id>`
and check the method's conditions. An explicit `pack-browse` request can list
methods without trigger facts; browsing is not a suitability claim.

For Bot role templates, use the pinned commands above. Look up the exact
role by slug or use the literal query `bot role template` with `--limit 30`.
The kit README's role examples use the bundled default. Do not copy them
for a pinned lookup. Open only the selected role section and its portable contract
as needed, from the pinned distribution revision. The selection snapshot
covers the catalog row, not the linked instructions. Treat both pieces as
guidance, not installed Bots, grants, schedules or proof of host readiness.

For a supplied core resource use
`library --store <selected-path> --require-existing-store selection <id> --source supplied --kit-dir <pinned-catalog>`.
For core history use
`library --store <selected-path> --require-existing-store selection-history <id> --source supplied --kit-dir <pinned-catalog>`.

For a method from the selected optional pack, keep the same verified binding
used to open it:

- Selection: `library --store <selected-path> --pack-binding <verified-binding> selection <method-id> --source supplied`.
- History: `library --store <selected-path> --pack-binding <verified-binding> selection-history <method-id> --source supplied`.

The binding pins both core and pack. Do not substitute a core-only
`--kit-dir` lookup for a pack read or fall back to it if a binding fails.

Use `--source saved` for saved resources; they do not use a catalog or pack.
Check effective state, source, exact ID and revision (content or distribution
revision and selection revision as applicable).
History can outlive a catalog. Check the pin independently. Revision 0 and
empty history are valid only after a ready-store read. The same ID in
`supplied` and `saved` means distinct resources.

## Scoped lookup result

For a focused Discovery lookup, return the result with the requested
`question`, actual `consumer_ref`, Library `scope_ref`, and `target`
(`core` or `method-pack`). Include `status` and an `evidence_ref` the
consumer can reopen:

| Status | Evidence |
| --- | --- |
| `matches` or `empty` | Successful scoped output and the verified `store_ref` and `pin_ref`. A pack pin identifies the verified pack binding. Only classify no matches as `empty` after that bound read completed. |
| `unavailable` | The blocker, such as missing access or an unverifiable pin. Include the intended `store_ref` and `pin_ref` if known; do not fall back. |
| `unconfigured` | Readback showing the scope has no configured binding. Omit `store_ref`; include the intended `pin_ref` if known. This is not an empty result. |

Unbound `pack-discover` can return an empty payload without reading the pack.
Neither that payload nor a core result answers a method-pack request.
For a successful pack lookup, cite a receipt that ties the output to the
actual invocation: verified binding and pin, node, facts passed (including
none), and exit status. The consumer must reopen the receipt; a binding
verified separately from the execution does not prove it was used.
For [reused evidence](../harness-setup/RECORD-FORMAT.md#scoped-library-read-evidence),
return the earlier successful result with the separate current readback.
The consumer owns any choice that uses or does not need the result.

## Selection handoff

Use the live read in the consumer's authorized store and scope. Return a v1
[`selection`](../../../kit/STAGE-CONTRACTS.md#library--consumer-selection)
with `store_ref`, `scope_ref`, the CLI's `source` and canonical `id`,
`revision` as `selection_revision`, and the observed `enabled`, `available`
and `effective` (`enabled` and `available`) state. Include `evidence_refs`
for the readback and provenance plus `lineage_ref` or `hold_ref` when relevant.

| Source | Revision and snapshot evidence |
| --- | --- |
| `supplied` (core) | Use the revision of the core catalog actually read as `distribution_revision`. For an available snapshot from that read, use `current_snapshot.sha256` as `digest`. |
| `supplied` (optional method) | Use the verified pack distribution revision or index pin as `distribution_revision`, not the core revision. Use the available bound selection's `current_snapshot.sha256` as `digest`. Keep `pack-show` provenance and `body_sha256` in the evidence from the same binding. |
| `saved` | Use `current_snapshot.revision` as `content_revision`; omit it if unavailable. A saved snapshot does not require a digest. |

Keep selection revision separate from content/distribution revision. Check
owner and scope against the actual consumer before using any stored record.
Two Bots may share a Library, but each needs its own scoped selection and
adoption evidence. A supplied CSV snapshot covers the row, not linked
content. Pin the template and linked content to the same distribution
revision. If store, scope, revision or identity is unverified, return the
blocker rather than guessing a handoff. A possible rename is a hold, not
proof of lineage.

The consumer must reread the live selection with the same store, scope and pin
before an independently authorized application. Disabled,
unavailable or unreconciled choices do not confer permission to use raw catalog
content. Return source evidence and its limits, not approval, applied state
or a claim about the current external consumer inventory.

## Lineage

During a known or suspected catalog, ID or source migration, use attributable
source history or an authorized confirmed mapping. Never infer lineage merely
from the same ID, name, text or CLI default. If identity may have moved and is
not reconciled, return unverified for that candidate, even if the new ID appears
enabled. Do not block unrelated verified candidates. A verified equivalent must
retain the old exclusion in the same authorized scope; never auto-restore.

For the [shipped piece-slug upgrade](../../../kit/LIBRARY.md#upgrading-from-letter-number-piece-ids),
the catalog's explicit alias resolves to one selection stream even after content
edits. Read the live selection via the slug and use it for writes and grants.

The [supplied rename guard](../../../kit/LIBRARY.md#renaming-an-excluded-supplied-piece-or-rule)
only holds exact ID-only supplied piece/rule matches to absent predecessors in
the **same store**. `possible_previous_ids` is evidence of a hold, not proof
of identity. Confirm the predecessor from source evidence and inspect its
selection/history. With explicit authority to record the migration, use
`disable` on the replacement with a top-level `confirm_rename_from` equal
to the exact predecessor ID and preserve predecessor owner/scope. Use the live
replacement selection revision and the [write guard](WRITE.md#write-guard).
Read back `inherit-disable` and its predecessor/revision, the replacement's
ineffective selection and the unchanged old history. Keep the candidate
unselectable without authorization to record the migration.

The CLI does not infer lineage for non-ID edits, across sources, across stores
or across distributors, or for Markdown resources. Where the CLI confirmation
is unsupported, keep a known or suspected replacement out of selection until
an authorized equivalent exclusion is recorded and verified in the intended
scope; for a verified replacement this may be an explicit authorized disable
with separate lineage evidence, not a claimed CLI inheritance. Keep the
predecessor history. Restoring requires explicit authority for the current
identity, and does not apply it to a consumer.
