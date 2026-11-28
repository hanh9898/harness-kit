# Save and read a Library fixture

From the repository root, paste the entire block into Bash or another
POSIX-compatible shell. It requires Python 3 and `mktemp -d`:

```sh
(
  set -eu
  export PYTHONDONTWRITEBYTECODE=1
  tmp="$(mktemp -d)"
  trap 'rm -rf -- "$tmp"' EXIT
  cat > "$tmp/resource.json" <<'JSON'
{
  "id": "quickstart-note",
  "name": "Quickstart note",
  "kind": "rule",
  "owner": "Fixture reader",
  "scope": "personal",
  "content": "Check one claim against its source before sharing.",
  "sources": [{"reference": "fixture:sample", "certainty": "stated"}],
  "conditions": ["Verify the claim against its cited source."],
  "gaps": [],
  "origin": null,
  "evidence": [],
  "continuation": "Review the next claim before sharing.",
  "decision": {
    "authority": "Disposable local fixture",
    "rationale": "Demonstrate a saved-resource read",
    "methods": [],
    "standards": []
  }
}
JSON
  python3 -B -I kit/scripts/library --store "$tmp/library.sqlite3" \
    save --input "$tmp/resource.json" --expect-revision 0
  python3 -B -I kit/scripts/library --store "$tmp/library.sqlite3" \
    show quickstart-note
)
```

The first command prints JSON with revision `1` and a `No execution evidence`
warning. `show` prints the saved resource. Relevant output fields (other JSON
keys omitted):

```json
{
  "id": "quickstart-note",
  "revision": 1,
  "resource": {
    "id": "quickstart-note",
    "content": "Check one claim against its source before sharing."
  },
  "consumption": "Requires checking conditions and gaps; saving is not adoption."
}
```

The input, database, and any SQLite journal/sidecar writes are confined to the
temporary fixture under `$tmp`; `show` reads that fixture, and the exit trap
removes it. Python bytecode writes are disabled. `mktemp -d` honors `TMPDIR`; set
`TMPDIR` to a location outside the checkout if you want the temporary fixture
itself outside the checkout. Reading an existing Library store requires Linux
x86-64 or ARM64 with Landlock ABI 3 or later; on unsupported hosts the CLI
fails closed.

This is a disposable local CLI fixture, not a configured consumer store. It
does not invoke an agent host, change a selection, or qualify a native Library
route. Before using a real store, follow the
[Library read contract](../../skills/harness/harness-library/READ.md).
