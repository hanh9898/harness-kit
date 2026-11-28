"""Re-run the pinned Harness v1 TLC invariant, mutant, and witness checks."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
from pathlib import PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional, Tuple
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
BUNDLE_MANIFEST = ROOT / "verification" / "tlc" / "bundle-manifest.json"
BUNDLE_MANIFEST_SHA256 = "86e0879d3d5eee281dbec14ae7704bce114423ced12bde395f041b6693d08305"
MODEL_RELATIVE = "tlc/HarnessV1.tla"
CONFIG_RELATIVE = "tlc/HarnessV1.cfg"
EXPECTED_RELATIVE = "tlc/results.tsv"
BUNDLE_FILE_PATHS = frozenset(
    {
        MODEL_RELATIVE,
        CONFIG_RELATIVE,
        "tlc/Bot.cfg",
        "tlc/Proposal.cfg",
        EXPECTED_RELATIVE,
    }
)
TLC_URL = "https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar"
TLC_VERSION = "TLC2 2.19 (revision 5a47802)"
TLC_SHA256 = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
FAULT_ASSIGNMENT = 'CONSTANT Fault = "none"'
MAX_WORKERS = 4
JAVA_TIMEOUT_SECONDS = 60

MUTANTS = {
    "install-in-inspect": "SetupReadOnly",
    "missing-original": "SetupOriginals",
    "silence": "SetupExplicit",
    "skip-spec-approval": "SpecApproval",
    "skip-split": "SplitApproval",
    "product-fallback": "HarnessOnly",
    "missing-implement": "ThreeOverrides",
    "late-revoke": "RevocationFence",
    "unknown-replay": "NoWorkReplay",
    "wal-sidecar": "NoSidecar",
    "stale-issue": "NoStaleGrantIssue",
    "stale-cas": "LibraryCommitCAS",
    "store-revoke": "LibraryCommitCAS",
    "grant-replay": "GrantSingleUse",
    "inbox-revision": "InboxRevision",
    "reply-grant": "NoReplyGrant",
    "empty-memory": "MemoryNotEmpty",
    "advice-write": "ObserveNoWrite",
    "cross-rollback": "IndependentTargets",
    "foreign-source": "SourceIdentity",
    "user-only": "NoUserOnly",
    "missing-contract": "BotSelections",
    "skip-resume": "FreshWorker",
    "skip-readback": "TriggerReadback",
    "neighbor-trigger": "TriggerIsolation",
    "wake-replay": "WakeOnce",
    "overlap-host": "DrainBeforeRebind",
    "pilot-no-authorization": "B8PilotAuthorized",
    "skip-owner-review": "B8OwnerReview",
    "proposal-write": "ProposalReadOnly",
    "proposal-sidecar": "ProposalReadOnly",
    "proposal-question": "ProposalNoEarlyAsk",
    "proposal-silence": "ProposalNeedsPick",
    "proposal-no-grant": "ProposalNeedsGrant",
}

WITNESSES = (
    "NoSetupWitness",
    "NoWorkWitness",
    "NoPairWitness",
    "NoWriteWitness",
    "NoWalWitness",
    "NoInboxWitness",
    "NoMemoryWitness",
    "NoEvolveWitness",
    "NoBotWitness",
    "NoProposalsWitness",
    "NoDirectWitness",
    "NoPickedEffectWitness",
    "NoB8ReviewWitness",
    "NoNoOfferWitness",
)


@dataclass(frozen=True)
class Case:
    name: str
    fault: str
    invariant: Optional[str]
    witness: bool = False


@dataclass(frozen=True)
class Expectation:
    return_code: int
    invariant: str
    steps: int


@dataclass(frozen=True)
class Bundle:
    model: Path
    config: Path
    expected: Path


def build_cases() -> List[Case]:
    cases = [Case("baseline", "none", None)]
    cases.extend(Case(name, name, invariant) for name, invariant in MUTANTS.items())
    cases.extend(Case(name, "none", name, witness=True) for name in WITNESSES)
    return cases


def load_expectations(path: Path) -> Dict[str, Expectation]:
    expectations = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        columns = line.split("\t")
        if len(columns) != 5:
            raise ValueError("expected.tsv line {} must have five tab-separated columns".format(line_number))
        name, return_code, invariant, steps, _trace = columns
        if name in expectations:
            raise ValueError("duplicate case in expected.tsv: {}".format(name))
        try:
            expectations[name] = Expectation(int(return_code), invariant, int(steps))
        except ValueError as error:
            raise ValueError("invalid numeric result in expected.tsv line {}".format(line_number)) from error
    return expectations


def load_bundle_manifest() -> Dict[str, str]:
    raw_manifest = BUNDLE_MANIFEST.read_bytes()
    manifest_sha256 = hashlib.sha256(raw_manifest).hexdigest()
    if manifest_sha256 != BUNDLE_MANIFEST_SHA256:
        raise ValueError(
            "bundle manifest SHA-256 mismatch: expected {}, got {}".format(BUNDLE_MANIFEST_SHA256, manifest_sha256)
        )
    try:
        manifest = json.loads(raw_manifest.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("bundle manifest is not valid UTF-8 JSON") from error
    if not isinstance(manifest, dict) or manifest.get("format_version") != 1:
        raise ValueError("unsupported bundle manifest format")
    files = manifest.get("files")
    if not isinstance(files, dict) or set(files) != BUNDLE_FILE_PATHS:
        raise ValueError("bundle manifest must pin exactly the five model, config, and result files")
    for relative_path, expected_sha256 in files.items():
        if not isinstance(expected_sha256, str) or re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is None:
            raise ValueError("bundle manifest has an invalid SHA-256 for {}".format(relative_path))
    source_sha256 = manifest.get("source_archive_sha256")
    if not isinstance(source_sha256, str) or re.fullmatch(r"[0-9a-f]{64}", source_sha256) is None:
        raise ValueError("bundle manifest has an invalid source archive SHA-256")
    return files


def verify_bundle_files(bundle_dir: Path, file_hashes: Dict[str, str]) -> Dict[str, Path]:
    root = bundle_dir.expanduser().resolve()
    if not root.is_dir():
        raise ValueError("TLC bundle directory does not exist: {}".format(root))
    verified = {}
    for relative_path, expected_sha256 in file_hashes.items():
        relative = PurePosixPath(relative_path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("invalid path in TLC bundle manifest: {}".format(relative_path))
        path = root.joinpath(*relative.parts).resolve()
        try:
            path.relative_to(root)
        except ValueError as error:
            raise ValueError("TLC bundle file escapes its directory: {}".format(relative_path)) from error
        if not path.is_file():
            raise ValueError("TLC bundle file is missing: {}".format(relative_path))
        actual_sha256 = sha256_file(path)
        if actual_sha256 != expected_sha256:
            raise ValueError(
                "TLC bundle SHA-256 mismatch for {}: expected {}, got {}".format(
                    relative_path, expected_sha256, actual_sha256
                )
            )
        verified[relative_path] = path
    return verified


def verify_bundle(bundle_dir: Path) -> Bundle:
    files = verify_bundle_files(bundle_dir, load_bundle_manifest())
    return Bundle(files[MODEL_RELATIVE], files[CONFIG_RELATIVE], files[EXPECTED_RELATIVE])


def validate_manifest(bundle: Bundle) -> Dict[str, Expectation]:
    cases = build_cases()
    expectations = load_expectations(bundle.expected)
    case_names = {case.name for case in cases}
    if len(MUTANTS) != 34 or len(WITNESSES) != 14:
        raise ValueError("the TLC suite must contain 34 mutants and 14 witnesses")
    if len(cases) != 49 or set(expectations) != case_names:
        raise ValueError("results.tsv must describe the baseline, every mutant, and every witness")

    config_invariants = set(bundle.config.read_text(encoding="utf-8").split("INVARIANTS", 1)[1].split())
    if len(config_invariants) != 34:
        raise ValueError("HarnessV1.cfg must check all 34 baseline invariants")
    defined_operators = set(re.findall(r"(?m)^([A-Za-z][A-Za-z0-9_]*)\s*==", bundle.model.read_text(encoding="utf-8")))

    for case in cases:
        expected = expectations[case.name]
        expected_return_code = 0 if case.name == "baseline" else 12
        expected_invariant = case.invariant or "-"
        if expected.return_code != expected_return_code or expected.invariant != expected_invariant:
            raise ValueError("results.tsv disagrees with case definition for {}".format(case.name))
        if case.name == "baseline" and expected.steps != 0:
            raise ValueError("baseline must have zero trace steps")
        if case.name != "baseline" and expected.steps < 1:
            raise ValueError("fault and witness cases must have a non-empty trace")
        if case.invariant and case.invariant not in defined_operators:
            raise ValueError("model does not define expected invariant {}".format(case.invariant))
        if not case.witness and case.invariant and case.invariant not in config_invariants:
            raise ValueError("baseline config does not check mutant invariant {}".format(case.invariant))
    return expectations


def render_config(base_config: str, case: Case) -> str:
    if base_config.count(FAULT_ASSIGNMENT) != 1:
        raise ValueError("HarnessV1.cfg must contain exactly one default Fault assignment")
    config = base_config.replace(FAULT_ASSIGNMENT, 'CONSTANT Fault = "{}"'.format(case.fault), 1)
    if case.witness:
        if not case.invariant:
            raise ValueError("witness cases must name their witness invariant")
        config += "\nINVARIANT {}\n".format(case.invariant)
    return config


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_jar(path: Path) -> Path:
    if not path.is_file():
        raise ValueError("TLC JAR does not exist: {}".format(path))
    actual = sha256_file(path)
    if actual != TLC_SHA256:
        raise ValueError("TLC JAR SHA-256 mismatch: expected {}, got {}".format(TLC_SHA256, actual))
    return path


def acquire_jar(path: Optional[str], temporary_dir: Path) -> Path:
    if path:
        return verify_jar(Path(path).expanduser().resolve())

    jar = temporary_dir / "tla2tools.jar"
    request = Request(TLC_URL, headers={"User-Agent": "harness-kit-tlc-verifier"})
    with urlopen(request, timeout=60) as response, jar.open("wb") as destination:
        shutil.copyfileobj(response, destination)
    return verify_jar(jar)


def find_java() -> str:
    java = shutil.which(os.environ.get("JAVA", "java"))
    if java is None:
        raise RuntimeError("Java 17 is required; java was not found on PATH")
    result = subprocess.run([java, "-version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    version = re.search(r'version "(\d+)', result.stdout)
    if result.returncode != 0 or version is None or int(version.group(1)) != 17:
        raise RuntimeError("Java 17 is required; java -version reported the following\n{}".format(result.stdout.strip()))
    return java


def run_case(case: Case, java: str, jar: Path, base_config: str, model: Path, workspace: Path) -> Tuple[Case, int, str]:
    config_path = workspace / "{}.cfg".format(case.name)
    config_path.write_text(render_config(base_config, case), encoding="utf-8")
    java_temporary = java_temp_directory(case, workspace)
    result = subprocess.run(
        [
            java,
            "-Djava.io.tmpdir={}".format(java_temporary),
            "-Xmx192m",
            "-XX:+UseParallelGC",
            "-cp",
            str(jar),
            "tlc2.TLC",
            "-workers",
            "1",
            "-metadir",
            str(workspace / ("state-" + case.name)),
            "-config",
            str(config_path),
            model.name,
        ],
        cwd=str(model.parent),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
        timeout=JAVA_TIMEOUT_SECONDS,
    )
    return case, result.returncode, result.stdout


def java_temp_directory(case: Case, workspace: Path) -> Path:
    path = workspace / ("java-temp-" + case.name)
    path.mkdir()
    return path


def check_case(case: Case, return_code: int, output: str, expected: Expectation) -> Tuple[str, int, str, int, str]:
    violation = re.search(r"Invariant (\w+) is violated", output)
    actual_invariant = violation.group(1) if violation else "-"
    state_names = re.findall(r"State \d+: <([A-Za-z][A-Za-z0-9_]*)", output)
    steps = max(0, len(state_names) - 1)
    failures = []
    if return_code != expected.return_code:
        failures.append("exit {} (expected {})".format(return_code, expected.return_code))
    if actual_invariant != expected.invariant:
        failures.append("invariant {} (expected {})".format(actual_invariant, expected.invariant))
    if steps != expected.steps:
        failures.append("trace depth {} (expected {})".format(steps, expected.steps))
    if case.name == "baseline" and "Model checking completed. No error has been found." not in output:
        failures.append("baseline completion message is missing")
    if failures:
        raise RuntimeError("{}: {}; TLC output follows\n{}".format(case.name, "; ".join(failures), output[-5000:]))

    trace = " > ".join(state_names)
    if not trace:
        summaries = [
            line.strip()
            for line in output.splitlines()
            if re.search(r"\b\d+ states generated,\s+\d+ distinct states\b", line)
        ]
        trace = summaries[-1] if summaries else "-"
    return case.name, return_code, actual_invariant, steps, trace


def run_suite(jar: Path, java: str, expectations: Dict[str, Expectation], bundle: Bundle) -> None:
    base_config = bundle.config.read_text(encoding="utf-8")
    cases = build_cases()
    with tempfile.TemporaryDirectory(prefix="harness-kit-tlc-") as temporary:
        workspace = Path(temporary)
        with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(cases))) as workers:
            results = list(
                workers.map(
                    lambda case: run_case(case, java, jar, base_config, bundle.model, workspace),
                    cases,
                )
            )
        checked = [check_case(case, return_code, output, expectations[case.name]) for case, return_code, output in results]

    print("case\texit\tinvariant\tsteps\ttrace")
    for row in checked:
        print("\t".join(str(value) for value in row))
    print("PASS: baseline, 34 mutants, and 14 witnesses matched all 49 expected TLC outcomes.")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--jar",
        default=os.environ.get("TLA2TOOLS_JAR"),
        help="use a local TLC JAR (it must match the pinned SHA-256); downloads the pinned JAR by default",
    )
    parser.add_argument(
        "--bundle-dir",
        default=os.environ.get("TLC_BUNDLE_DIR"),
        help="directory containing the five owner-supplied, SHA-256-pinned TLC input files",
    )
    arguments = parser.parse_args(argv)
    try:
        if not arguments.bundle_dir:
            raise ValueError(
                "owner-supplied TLC bundle is required; pass --bundle-dir or set TLC_BUNDLE_DIR"
            )
        bundle = verify_bundle(Path(arguments.bundle_dir))
        expectations = validate_manifest(bundle)
        java = find_java()
        with tempfile.TemporaryDirectory(prefix="harness-kit-tlc-jar-") as temporary:
            jar = acquire_jar(arguments.jar, Path(temporary))
            run_suite(jar, java, expectations, bundle)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print("TLC verification failed: {}".format(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
