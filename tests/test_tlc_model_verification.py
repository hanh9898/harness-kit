"""Regression checks for the pinned Harness v1 TLC runner."""

import hashlib

import pytest

from tools.check_tlc import (
    BUNDLE_FILE_PATHS,
    BUNDLE_MANIFEST,
    BUNDLE_MANIFEST_SHA256,
    ROOT,
    TLC_SHA256,
    Case,
    Expectation,
    build_cases,
    check_case,
    java_temp_directory,
    load_bundle_manifest,
    main,
    render_config,
    sha256_file,
    verify_bundle,
    verify_bundle_files,
    verify_jar,
)


def test_case_matrix_and_hash_manifest_cover_all_inputs():
    files = load_bundle_manifest()

    assert len(build_cases()) == 49
    assert len(BUNDLE_FILE_PATHS) == 5
    assert set(files) == BUNDLE_FILE_PATHS
    assert len(TLC_SHA256) == 64


def test_mutant_and_witness_configs_keep_faults_isolated():
    base_config = 'CONSTANT Fault = "none"\n'
    cases = {case.name: case for case in build_cases()}

    mutant = render_config(base_config, cases["late-revoke"])
    assert 'CONSTANT Fault = "late-revoke"' in mutant
    assert mutant.count("INVARIANT ") == 0

    witness = render_config(base_config, cases["NoSetupWitness"])
    assert 'CONSTANT Fault = "none"' in witness
    assert witness.endswith("INVARIANT NoSetupWitness\n")


def test_tlc_workflow_requires_bundle_and_has_no_schedule():
    workflow = (ROOT / ".github" / "workflows" / "tlc-model.yml").read_text(encoding="utf-8")
    assert "  pull_request:" in workflow
    assert "  workflow_dispatch:" in workflow
    assert "schedule:" not in workflow
    assert '--bundle-dir "$RUNNER_TEMP/tlc-model-bundle"' in workflow


def test_parallel_cases_get_isolated_java_temp_directories(tmp_path):
    cases = build_cases()[:2]
    paths = [java_temp_directory(case, tmp_path) for case in cases]

    assert paths[0] != paths[1]
    assert all(path.is_dir() for path in paths)


def test_checked_in_manifest_hash_is_pinned():
    assert sha256_file(BUNDLE_MANIFEST) == BUNDLE_MANIFEST_SHA256


def test_bundle_verification_rejects_a_changed_model(tmp_path):
    relative_path = "tlc/HarnessV1.tla"
    model = tmp_path / relative_path
    model.parent.mkdir()
    original = b"Next == \\/ DeclineProposal \\/ Continue\n"
    expected_hash = hashlib.sha256(original).hexdigest()
    model.write_bytes(original)

    assert verify_bundle_files(tmp_path, {relative_path: expected_hash})[relative_path] == model.resolve()

    model.write_bytes(original.replace(b"DeclineProposal", b""))
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        verify_bundle_files(tmp_path, {relative_path: expected_hash})


def test_missing_owner_bundle_fails_closed(tmp_path):
    with pytest.raises(ValueError, match="TLC bundle file is missing"):
        verify_bundle(tmp_path)


def test_runner_requires_owner_bundle_before_acquiring_jar(monkeypatch, capsys):
    monkeypatch.delenv("TLC_BUNDLE_DIR", raising=False)

    assert main([]) == 1
    assert "owner-supplied TLC bundle is required" in capsys.readouterr().err


def test_verify_jar_rejects_unpinned_bytes(tmp_path):
    jar = tmp_path / "wrong.jar"
    jar.write_bytes(b"not the pinned TLC jar")

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        verify_jar(jar)


@pytest.mark.parametrize(
    ("return_code", "output", "failure"),
    [
        (
            12,
            "Invariant OtherInvariant is violated.\n"
            "State 1: <Init line 1, col 1 to line 1, col 2 of module HarnessV1>\n"
            "State 2: <Step line 2, col 1 to line 2, col 2 of module HarnessV1>\n"
            "State 3: <End line 3, col 1 to line 3, col 2 of module HarnessV1>\n",
            "invariant OtherInvariant",
        ),
        (
            0,
            "Invariant RevocationFence is violated.\n"
            "State 1: <Init line 1, col 1 to line 1, col 2 of module HarnessV1>\n"
            "State 2: <Step line 2, col 1 to line 2, col 2 of module HarnessV1>\n"
            "State 3: <End line 3, col 1 to line 3, col 2 of module HarnessV1>\n",
            "exit 0",
        ),
        (
            12,
            "Invariant RevocationFence is violated.\n"
            "State 1: <Init line 1, col 1 to line 1, col 2 of module HarnessV1>\n"
            "State 2: <Step line 2, col 1 to line 2, col 2 of module HarnessV1>\n",
            "trace depth 1",
        ),
    ],
)
def test_check_case_rejects_unexpected_invariant_exit_or_trace_depth(return_code, output, failure):
    case = Case("late-revoke", "late-revoke", "RevocationFence")
    expected = Expectation(12, "RevocationFence", 2)

    with pytest.raises(RuntimeError, match=failure):
        check_case(case, return_code, output, expected)


def test_check_case_rejects_baseline_without_success_completion():
    case = Case("baseline", "none", None)
    expected = Expectation(0, "-", 0)

    with pytest.raises(RuntimeError, match="baseline completion message is missing"):
        check_case(case, 0, "", expected)


def test_check_case_reports_final_baseline_state_summary():
    case = Case("baseline", "none", None)
    expected = Expectation(0, "-", 0)
    output = (
        "Finished computing initial states: 3 distinct states generated.\n"
        "44 states generated, 31 distinct states found, 0 states left on queue.\n"
        "Model checking completed. No error has been found.\n"
    )

    result = check_case(case, 0, output, expected)

    assert result[-1] == "44 states generated, 31 distinct states found, 0 states left on queue."
