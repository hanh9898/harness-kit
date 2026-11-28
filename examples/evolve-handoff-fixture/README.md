# Check an Evolve prepare handoff fixture

From the repository root, paste the entire block into Bash or another
POSIX-compatible shell. It requires Python 3 and `mktemp -d`:

```sh
(
  set -eu
  export PYTHONDONTWRITEBYTECODE=1
  tmp="$(mktemp -d)"
  trap 'rm -rf -- "$tmp"' EXIT
  cat > "$tmp/prepare.json" <<'JSON'
{
  "version": 1,
  "operation": "prepare",
  "request_ref": "request:quickstart",
  "scope_ref": "scope:local-fixture",
  "decision_ref": "decision:quickstart@1",
  "acceptance": ["Check a handoff's JSON shape."],
  "dependency_refs": [],
  "needed_route_refs": ["route:ticket-draft@1"],
  "spec_ref": "spec:quickstart@1"
}
JSON
  python3 -B -I kit/scripts/check-stage-handoff "$tmp/prepare.json" --expect-operation prepare
)
```

Expected output:

```text
OK: v1 prepare handoff shape is valid
```

The sample file is written under `$tmp`, and the exit trap removes it. Python
bytecode writes are disabled, so the command writes no files outside that
temporary fixture. `mktemp -d` honors `TMPDIR`; set `TMPDIR` to a location
outside the checkout if you want the temporary fixture itself outside it. This
checks shape only: references are not resolved, and no agent host, tracker, or
native Evolve route is invoked or qualified. See the
[Evolve skill](../../skills/harness/harness-evolve/SKILL.md) for its actual
workflow and separate effect gates.
