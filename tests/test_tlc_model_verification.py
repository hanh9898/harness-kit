"""Contract tests for the owner-run Harness v1 TLC runner."""

import hashlib
import json
from pathlib import Path
import subprocess

import pytest

import tools.check_tlc as check_tlc
from tools.check_tlc import (
    BUNDLE_FILE_PATHS,
    BUNDLE_MANIFEST,
    BUNDLE_MANIFEST_SHA256,
    Case,
    Expectation,
    build_cases,
    check_case,
    final_state_summary,
    java_temp_directory,
    load_bundle_manifest,
    render_config,
    sha256_file,
    verify_jar,
)


def test_case_matrix_and_manifest_cover_pinned_inputs():
    files = load_bundle_manifest()

    assert len(build_cases()) == 49
    assert len(BUNDLE_FILE_PATHS) == 5
    assert set(files) == BUNDLE_FILE_PATHS
    assert sha256_file(BUNDLE_MANIFEST) == BUNDLE_MANIFEST_SHA256


def test_mutant_and_witness_configs_keep_faults_isolated():
    base_config = 'CONSTANT Fault = "none"\n'
    cases = {case.name: case for case in build_cases()}

    mutant = render_config(base_config, cases["late-revoke"])
    assert 'CONSTANT Fault = "late-revoke"' in mutant
    assert mutant.count("INVARIANT ") == 0

    witness = render_config(base_config, cases["NoSetupWitness"])
    assert 'CONSTANT Fault = "none"' in witness
    assert witness.endswith("INVARIANT NoSetupWitness\n")


def test_contract_workflow_is_pr_manual_and_does_not_run_tlc():
    workflow = (check_tlc.ROOT / ".github" / "workflows" / "tlc-runner-contract.yml").read_text(encoding="utf-8")
    assert "name: TLC runner contract (does not run TLC)" in workflow
    assert "  pull_request:" in workflow
    assert "  workflow_dispatch:" in workflow
    assert "schedule:" not in workflow
    assert "tools/check_tlc.py" not in workflow
    assert "does not run TLC" in workflow


def test_parallel_cases_get_isolated_java_temp_directories(tmp_path):
    paths = [java_temp_directory(case, tmp_path) for case in build_cases()[:2]]

    assert paths[0] != paths[1]
    assert all(path.is_dir() for path in paths)


def test_find_java_resolves_relative_environment_path(tmp_path, monkeypatch):
    executable = tmp_path / "jdk" / "bin" / "java"
    executable.parent.mkdir(parents=True)
    shim = executable.parent / "java-shim"
    shim.write_text(
        '#!/bin/sh\ncase "$0" in */java) printf \'openjdk version "17.0.1"\\n\' ;; *) exit 9 ;; esac\n',
        encoding="utf-8",
    )
    shim.chmod(0o755)
    executable.symlink_to(shim)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("JAVA", "./jdk/bin/java")

    java = check_tlc.find_java()
    result = subprocess.run([java, "-version"], cwd=elsewhere, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert Path(java).is_absolute()
    assert Path(java).name == "java"
    assert result.returncode == 0
    assert 'version "17.0.1"' in result.stdout


def test_find_java_preserves_symlink_parent_components(tmp_path, monkeypatch):
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    target = tmp_path / "target-jdk"
    (target / "nested").mkdir(parents=True)
    (checkout / "jdk").symlink_to(target / "nested", target_is_directory=True)

    java = target / "bin" / "java"
    java.parent.mkdir()
    java.write_text('#!/bin/sh\nprintf \'openjdk version "17.0.1"\\n\'\n', encoding="utf-8")
    java.chmod(0o755)
    decoy = checkout / "bin" / "java"
    decoy.parent.mkdir()
    decoy.write_text('#!/bin/sh\nprintf \'openjdk version "18.0.1"\\n\'\n', encoding="utf-8")
    decoy.chmod(0o755)

    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(checkout)
    monkeypatch.setenv("JAVA", "./jdk/../bin/java")

    resolved_java = check_tlc.find_java()
    result = subprocess.run([resolved_java, "-version"], cwd=elsewhere, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert Path(resolved_java).is_absolute()
    assert Path(resolved_java).parts[-4:] == ("jdk", "..", "bin", "java")
    assert result.returncode == 0
    assert 'version "17.0.1"' in result.stdout

    monkeypatch.setenv("JAVA", str(java))
    assert check_tlc.find_java() == str(java)


def test_verify_jar_rejects_unpinned_bytes(tmp_path):
    jar = tmp_path / "wrong.jar"
    jar.write_bytes(b"not the pinned TLC jar")

    with pytest.raises(ValueError, match="TLC JAR SHA-256 mismatch"):
        verify_jar(jar)


def write_synthetic_bundle(tmp_path):
    bundle_dir = tmp_path / "bundle"
    invariants = sorted(set(check_tlc.MUTANTS.values()))
    while len(invariants) < 34:
        invariants.append("SyntheticInvariant{}".format(len(invariants)))
    model_invariants = set(invariants)
    model_invariants.update(case.invariant for case in build_cases() if case.invariant)
    model = "---- MODULE HarnessV1 ----\n" + "\n".join("{} == TRUE".format(name) for name in sorted(model_invariants))
    config = 'CONSTANT Fault = "none"\nINVARIANTS\n' + "\n".join(invariants) + "\n"
    expected = "\n".join(
        "{}\t{}\t{}\t{}\tsynthetic".format(
            case.name,
            0 if case.name == "baseline" else 12,
            case.invariant or "-",
            0 if case.name == "baseline" else 1,
        )
        for case in build_cases()
    ) + "\n"
    contents = {
        "tlc/HarnessV1.tla": model.encode("utf-8"),
        "tlc/HarnessV1.cfg": config.encode("utf-8"),
        "tlc/Bot.cfg": b"synthetic Bot config\n",
        "tlc/Proposal.cfg": b"synthetic Proposal config\n",
        "tlc/results.tsv": expected.encode("utf-8"),
    }
    hashes = {}
    for relative_path, contents_bytes in contents.items():
        path = bundle_dir / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents_bytes)
        hashes[relative_path] = hashlib.sha256(contents_bytes).hexdigest()
    manifest = {
        "format_version": 1,
        "source_archive_sha256": hashlib.sha256(b"synthetic test source").hexdigest(),
        "files": hashes,
    }
    manifest_path = tmp_path / "synthetic-manifest.json"
    manifest_bytes = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    manifest_path.write_bytes(manifest_bytes)
    return bundle_dir, manifest_path, manifest_bytes


def patch_test_manifest(monkeypatch, manifest_path, manifest_bytes):
    monkeypatch.setattr(check_tlc, "BUNDLE_MANIFEST", manifest_path)
    monkeypatch.setattr(check_tlc, "BUNDLE_MANIFEST_SHA256", hashlib.sha256(manifest_bytes).hexdigest())


def test_main_verifies_and_starts_with_valid_synthetic_bundle(tmp_path, monkeypatch):
    bundle_dir, manifest_path, manifest_bytes = write_synthetic_bundle(tmp_path)
    patch_test_manifest(monkeypatch, manifest_path, manifest_bytes)
    verified = []
    suites = []
    original_verifier = check_tlc.verify_bundle

    def verify_and_record(path):
        bundle = original_verifier(path)
        verified.append(bundle)
        return bundle

    monkeypatch.setattr(check_tlc, "verify_bundle", verify_and_record)
    monkeypatch.setattr(check_tlc, "find_java", lambda: "synthetic-java")
    monkeypatch.setattr(check_tlc, "acquire_jar", lambda path, temporary_dir: temporary_dir / "synthetic.jar")
    monkeypatch.setattr(check_tlc, "run_suite", lambda jar, java, expected, bundle: suites.append((expected, bundle)))

    assert check_tlc.main(["--bundle-dir", str(bundle_dir)]) == 0
    assert len(verified) == 1
    assert len(suites) == 1
    assert len(suites[0][0]) == 49
    assert suites[0][1].model == bundle_dir / "tlc/HarnessV1.tla"


def test_main_rejects_tampered_synthetic_bundle_before_startup(tmp_path, monkeypatch, capsys):
    bundle_dir, manifest_path, manifest_bytes = write_synthetic_bundle(tmp_path)
    patch_test_manifest(monkeypatch, manifest_path, manifest_bytes)
    (bundle_dir / "tlc/HarnessV1.tla").write_text("---- MODULE Modified ----\n", encoding="utf-8")
    monkeypatch.setattr(check_tlc, "find_java", lambda: pytest.fail("Java must not start for a tampered bundle"))

    assert check_tlc.main(["--bundle-dir", str(bundle_dir)]) == 1
    assert "TLC bundle SHA-256 mismatch for tlc/HarnessV1.tla" in capsys.readouterr().err


def test_main_requires_bundle_and_fails_before_startup(monkeypatch, capsys):
    monkeypatch.delenv("TLC_BUNDLE_DIR", raising=False)
    monkeypatch.setattr(check_tlc, "find_java", lambda: pytest.fail("Java must not start without a bundle"))

    assert check_tlc.main([]) == 1
    assert "owner-supplied TLC bundle is required" in capsys.readouterr().err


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
    with pytest.raises(RuntimeError, match="baseline completion message is missing"):
        check_case(Case("baseline", "none", None), 0, "", Expectation(0, "-", 0))


def test_final_state_summary_uses_last_count_not_initial_count():
    output = (
        "Finished computing initial states: 3 distinct states generated.\n"
        "20 states generated, 17 distinct states found, 0 states left on queue.\n"
        "44 states generated, 31 distinct states found, 0 states left on queue.\n"
    )

    assert final_state_summary(output) == "44 states generated, 31 distinct states found, 0 states left on queue."
