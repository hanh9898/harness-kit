# Contributing

Run checks from the repository root with Python 3.10 or newer. Install pytest
and the pinned Markdown parser dependencies with
`python3 -m pip install pytest -r requirements-markdown-links.txt`. There is no
build step.

## Local checks

Run the full test suite and the repository checks before opening a pull request:

```sh
python3 -m pytest -q -p no:cacheprovider
python3 -I tools/check_boundary.py --strict
python3 -I tools/check_method_pack.py
python3 tools/check_kit.py --dir kit
python3 tools/skill_budget.py
```

Three generator tests are skipped when their source reports are unavailable; see
the [B8 test note](docs/harness-v1.md#unit-and-fixture-results).

## Pull-request gate

The `v1-guard` workflow runs on pull requests. It checks
`test_v1_structural_contract.py`, `test_library_read_no_write.py`,
`test_library_method_pack.py`, `test_setup_gates.py`, `test_setup_scope.py`,
`test_added_after_generation.py`, and `test_manifest_versions.py`. It also runs
`tests/test_m2_quickstarts.py -k "devin and not prepare"` and the strict
boundary and method-pack checks. Keep that check green. Whether it is required
by protected-branch settings is controlled by the repository owner.
