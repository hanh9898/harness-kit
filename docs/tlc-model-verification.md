# Reproduce the Harness v1 TLC checks

The checked-in model and configuration are under [`verification/tlc`](../verification/tlc/). Run from the repository root:

```sh
python3 tools/check_tlc.py
```

The runner requires Java 17 and fetches TLC2 2.19 (revision `5a47802`) from the official [TLA+ v1.7.4 release](https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar). It verifies the JAR's SHA-256 (`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`) before running. To use a local copy, set `TLA2TOOLS_JAR=/path/to/tla2tools.jar`; its checksum is still enforced. No Python packages are needed for the runner.

The suite checks the baseline's 34 invariants, 34 one-fault mutants, and 14 reachability witnesses. It compares each case's exit code, violated invariant (if any), and trace depth with [`expected.tsv`](../verification/tlc/expected.tsv). TLC can choose an equivalent trace, so trace text is reported but not compared byte-for-byte. Configs, metadata, and TLC state are created in temporary directories; the runner does not write generated files into the repository.

The source package used for this import is pinned by SHA-256 `0a5d545e4b0b9e37db6b04714c63759426ab59386a3335c46ed745466c661fb9`. The model, configs, and expected matrix are now versioned with this repository, so the private attachment is not needed to run the checks. The [`tlc-model` workflow](../.github/workflows/tlc-model.yml) runs on pull requests and manual dispatch only; recurring scheduling remains external.

These are bounded model checks over synthetic facts. They do not verify host behavior, live ACLs, real transactions, integrations, liveness, or delivery guarantees. Historical CLI probes and diagram rendering are separate from this automated TLC check.
