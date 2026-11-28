"""Regression checks for the pinned Harness v1 TLC runner."""

import pytest

from tools.check_tlc import (
    CONFIG,
    EXPECTED,
    MODEL,
    MUTANTS,
    TLC_SHA256,
    WITNESSES,
    Case,
    Expectation,
    build_cases,
    check_case,
    java_temp_directory,
    render_config,
    validate_manifest,
    verify_jar,
)


def test_expected_matrix_covers_all_invariants_mutants_and_witnesses():
    expected = validate_manifest()
    cases = build_cases()

    assert len(MUTANTS) == 34
    assert len(WITNESSES) == 14
    assert len(cases) == len(expected) == 49
    assert len(TLC_SHA256) == 64
    assert EXPECTED.is_file()
    assert MODEL.is_file()
    assert CONFIG.is_file()


def test_mutant_and_witness_configs_keep_faults_isolated():
    base_config = CONFIG.read_text(encoding="utf-8")
    cases = {case.name: case for case in build_cases()}

    mutant = render_config(base_config, cases["late-revoke"])
    assert 'CONSTANT Fault = "late-revoke"' in mutant
    assert mutant.count("INVARIANT ") == 0

    witness = render_config(base_config, cases["NoSetupWitness"])
    assert 'CONSTANT Fault = "none"' in witness
    assert witness.endswith("INVARIANT NoSetupWitness\n")


def test_tlc_workflow_has_pr_and_manual_triggers_without_a_schedule():
    workflow = (MODEL.parents[2] / ".github" / "workflows" / "tlc-model.yml").read_text(encoding="utf-8")
    assert "  pull_request:" in workflow
    assert "  workflow_dispatch:" in workflow
    assert "schedule:" not in workflow


def test_parallel_cases_get_isolated_java_temp_directories(tmp_path):
    cases = build_cases()[:2]
    paths = [java_temp_directory(case, tmp_path) for case in cases]

    assert paths[0] != paths[1]
    assert all(path.is_dir() for path in paths)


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
