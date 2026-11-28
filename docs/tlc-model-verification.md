# Harness v1 TLC runner contract and owner-run verification

The repository's pull-request and manual workflow runs only the runner contract tests. It **does not run TLC** and is not evidence that the model passes.

To run the actual model check locally or in an owner-controlled release procedure, provide the owner-supplied bundle to the runner:

```sh
python3 tools/check_tlc.py --bundle-dir /path/to/owner-supplied-bundle
```

The bundle must contain `tlc/HarnessV1.tla`, `tlc/HarnessV1.cfg`, `tlc/Bot.cfg`, `tlc/Proposal.cfg`, and `tlc/results.tsv`. Those files are not stored in this repository. The checked-in `verification/tlc/bundle-manifest.json` pins each file's SHA-256, and the runner verifies the manifest and every input before downloading TLC or starting Java. A missing bundle, missing file, or hash mismatch exits nonzero. `TLC_BUNDLE_DIR` can replace the `--bundle-dir` argument.

The source archive identifier is SHA-256 `0a5d545e4b0b9e37db6b04714c63759426ab59386a3335c46ed745466c661fb9`. Obtain the bundle directly from the repository owner; the repository and workflow contain no bundle URL or retrieval mechanism. The runner reads only the pinned TLA+, config, and results files. It does not run scripts, extra JARs, logs, or generated diagrams from the bundle.

The runner requires Java 17 and fetches TLC2 2.19 (revision `5a47802`) from the official [TLA+ v1.7.4 release](https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar). It verifies the JAR's SHA-256 (`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`). A local JAR can be supplied with `TLA2TOOLS_JAR`; its checksum is still enforced.

An owner-run model check covers the baseline's 34 invariants, 34 one-fault mutants, and 14 reachability witnesses, comparing exit code, violated invariant, and trace depth. TLC may choose an equivalent trace; traces are not compared or written to the repository. These bounded checks use synthetic facts and do not verify host behavior, live ACLs, transactions, integrations, liveness, or delivery guarantees. Recurring scheduling remains external.
