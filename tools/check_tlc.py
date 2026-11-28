"""Re-run the pinned Harness v1 TLC invariant, mutant, and witness checks."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional, Tuple
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "verification" / "tlc"
MODEL = MODEL_DIR / "HarnessV1.tla"
CONFIG = MODEL_DIR / "HarnessV1.cfg"
EXPECTED = MODEL_DIR / "expected.tsv"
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


def build_cases() -> List[Case]:
    cases = [Case("baseline", "none", None)]
    cases.extend(Case(name, name, invariant) for name, invariant in MUTANTS.items())
    cases.extend(Case(name, "none", name, witness=True) for name in WITNESSES)
    return cases


def load_expectations() -> Dict[str, Expectation]:
    expectations = {}
    for line_number, line in enumerate(EXPECTED.read_text(encoding="utf-8").splitlines(), 1):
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


def validate_manifest() -> Dict[str, Expectation]:
    cases = build_cases()
    expectations = load_expectations()
    case_names = {case.name for case in cases}
    if len(MUTANTS) != 34 or len(WITNESSES) != 14:
        raise ValueError("the TLC suite must contain 34 mutants and 14 witnesses")
    if len(cases) != 49 or set(expectations) != case_names:
        raise ValueError("expected.tsv must describe the baseline, every mutant, and every witness")

    config_invariants = set(CONFIG.read_text(encoding="utf-8").split("INVARIANTS", 1)[1].split())
    if len(config_invariants) != 34:
        raise ValueError("HarnessV1.cfg must check all 34 baseline invariants")
    defined_operators = set(re.findall(r"(?m)^([A-Za-z][A-Za-z0-9_]*)\s*==", MODEL.read_text(encoding="utf-8")))

    for case in cases:
        expected = expectations[case.name]
        expected_return_code = 0 if case.name == "baseline" else 12
        expected_invariant = case.invariant or "-"
        if expected.return_code != expected_return_code or expected.invariant != expected_invariant:
            raise ValueError("expected.tsv disagrees with case definition for {}".format(case.name))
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


def run_case(case: Case, java: str, jar: Path, base_config: str, workspace: Path) -> Tuple[Case, int, str]:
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
            "HarnessV1.tla",
        ],
        cwd=str(MODEL_DIR),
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
        trace = next((line.strip() for line in output.splitlines() if "states generated" in line), "-")
    return case.name, return_code, actual_invariant, steps, trace


def run_suite(jar: Path, java: str, expectations: Dict[str, Expectation]) -> None:
    base_config = CONFIG.read_text(encoding="utf-8")
    cases = build_cases()
    with tempfile.TemporaryDirectory(prefix="harness-kit-tlc-") as temporary:
        workspace = Path(temporary)
        with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(cases))) as workers:
            results = list(
                workers.map(
                    lambda case: run_case(case, java, jar, base_config, workspace),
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
    arguments = parser.parse_args(argv)
    try:
        expectations = validate_manifest()
        java = find_java()
        with tempfile.TemporaryDirectory(prefix="harness-kit-tlc-jar-") as temporary:
            jar = acquire_jar(arguments.jar, Path(temporary))
            run_suite(jar, java, expectations)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print("TLC verification failed: {}".format(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
