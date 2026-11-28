# Reproduce the Harness v1 TLC checks

Run from the repository root with an owner-supplied local bundle:

```sh
python3 tools/check_tlc.py --bundle-dir /path/to/owner-supplied-bundle
```

The bundle must contain `tlc/HarnessV1.tla`, `tlc/HarnessV1.cfg`, `tlc/Bot.cfg`, `tlc/Proposal.cfg`, and `tlc/results.tsv`. These files are intentionally not checked into this repository. `verification/tlc/bundle-manifest.json` pins each file's SHA-256; the runner also pins the manifest itself and rejects missing or modified inputs before it downloads TLC or starts model checking. `TLC_BUNDLE_DIR` can be used instead of `--bundle-dir`.

The source archive is identified by SHA-256 `0a5d545e4b0b9e37db6b04714c63759426ab59386a3335c46ed745466c661fb9`. Obtain the bundle from the repository owner; do not copy it, TLC traces, or generated diagrams into this repository. A bundle mismatch fails closed.

The runner requires Java 17 and fetches TLC2 2.19 (revision `5a47802`) from the official [TLA+ v1.7.4 release](https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar). It verifies the JAR's SHA-256 (`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`) before running. To use a local copy, set `TLA2TOOLS_JAR=/path/to/tla2tools.jar`; its checksum is still enforced. No Python packages are needed for the runner.

The suite checks the baseline's 34 invariants, 34 one-fault mutants, and 14 reachability witnesses. It compares each case's exit code, violated invariant (if any), and trace depth with the owner-supplied `results.tsv`. TLC can choose an equivalent trace, so trace text is reported but not compared byte-for-byte. Configs, metadata, and TLC state are created in temporary directories; the runner does not write generated files into the repository.

The PR/manual workflow expects the bundle at `$RUNNER_TEMP/tlc-model-bundle`. No bundle retrieval is configured in this repository; the TLC job fails explicitly when the owner has not supplied one rather than reporting a false verification pass. Recurring scheduling remains external.

These are bounded model checks over synthetic facts. They do not verify host behavior, live ACLs, real transactions, integrations, liveness, or delivery guarantees. Historical CLI probes and diagram rendering are separate from this automated TLC check.
