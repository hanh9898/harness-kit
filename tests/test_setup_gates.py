"""Executable Setup preflight and transition gate contracts."""
import json
import os
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import KIT, run

PREFLIGHT = KIT / "scripts/check-setup-preflight"
TRANSITION = KIT / "scripts/check-setup-transition"

MAIN_BRANCHES = [
    "Environment & authority",
    "Guidance & knowledge",
    "Capabilities",
    "Agent configuration & roles",
    "Coordination",
    "Verification & feedback",
    "State & continuation",
]
PASS_TWO_BRANCHES = {
    "Capabilities / Skills": "settled",
    "Coordination / Workflows": "settled",
    "Coordination / On demand / Hooks": "not-applicable",
    "Coordination / On demand / Automation": "not-applicable",
}


def run_json(script, *args, env=None, cwd=None):
    result = subprocess.run(
        [sys.executable, "-I", str(script), *map(str, args), "--json"],
        capture_output=True,
        text=True,
        env=env,
        cwd=cwd,
    )
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise AssertionError(f"expected JSON stdout, got {result.stdout!r}; stderr={result.stderr!r}")
    return result, report


def fake_path(tmp_path, *, crontab=""):
    fakebin = tmp_path / "fakebin"
    fakebin.mkdir()
    git = shutil.which("git")
    if git:
        (fakebin / "git").symlink_to(git)
    cron = fakebin / "crontab"
    cron.write_text(f"#!/bin/sh\nif [ \"$1\" = -l ]; then printf '%s' '{crontab}'; exit 0; fi\nexit 1\n", encoding="utf-8")
    cron.chmod(0o755)
    env = os.environ.copy()
    env["PATH"] = str(fakebin)
    env["HOME"] = str(tmp_path / "home")
    return env


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


BOT_TARGET = ["--bot-target", "devin:fixture-workspace/bot-fixture"]
BOT_EVIDENCE = {
    "--target-role-evidence": "evidence:fixture-bot-binding@1",
    "--bot-config-evidence": "evidence:fixture-current-config@2",
    "--writer-evidence": "evidence:fixture-native-writer@1",
    "--effect": "configure-bot=grant:fixture-config@1",
}


def test_host_managed_bot_apply_without_a_directory_is_read_only(tmp_path):
    env = fake_path(tmp_path)
    marker = tmp_path / "ran-local-probe"
    for probe in ("git", "crontab"):
        executable = Path(env["PATH"]) / probe
        executable.unlink(missing_ok=True)
        executable.write_text(f"#!/bin/sh\n: > '{marker}'\n", encoding="utf-8")
        executable.chmod(0o755)
    before = snapshot(tmp_path)
    before_paths = sorted(tmp_path.rglob("*"))

    result, report = run_json(
        PREFLIGHT, *BOT_TARGET, "--mode", "apply",
        *(arg for pair in BOT_EVIDENCE.items() for arg in pair), env=env, cwd=tmp_path,
    )

    assert result.returncode == 0, report
    assert report["target"] == BOT_TARGET[1]
    assert report["target_kind"] == "host-managed-bot"
    assert report["ready"] is True
    assert report["blockers"] == []
    assert report["effects"] == [{"name": "configure-bot", "grant_ref": "grant:fixture-config@1"}]
    assert report["facts"] == {"missing_tools": []}
    assert {signal["id"] for signal in report["signals"]} == {"host-evidence-refs-only"}
    assert snapshot(tmp_path) == before
    assert sorted(tmp_path.rglob("*")) == before_paths


@pytest.mark.parametrize("mode", ["inspect", "advice"])
def test_host_managed_bot_preview_needs_no_grant_or_apply_evidence(tmp_path, mode):
    result, report = run_json(PREFLIGHT, *BOT_TARGET, "--mode", mode, cwd=tmp_path)

    assert result.returncode == 0, report
    assert report["ready"] is True
    assert report["effects"] == []
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("option", "replacement", "blocker"), [
    ("--target-role-evidence", "", "target-role-unverified"),
    ("--bot-config-evidence", None, "bot-config-unverified"),
    ("--writer-evidence", " ", "external-writer-unverified"),
    ("--effect", None, "missing-effect-grant"),
    ("--effect", "configure-bot", "missing-effect-grant"),
    ("--effect", "install-upstream=grant:fixture-install@1", "unsupported-bot-effect"),
    ("--effect", "enable-trigger=grant:fixture-trigger@1", "unsupported-bot-effect"),
    ("--effect", "wake-bot=grant:fixture-wake@1", "unsupported-bot-effect"),
    ("--requires-tool", "fixture-missing-tool", "missing-tool"),
])
def test_host_managed_bot_apply_keeps_each_gate(tmp_path, option, replacement, blocker):
    options = dict(BOT_EVIDENCE)
    if replacement is None:
        del options[option]
    else:
        options[option] = replacement

    result, report = run_json(
        PREFLIGHT, *BOT_TARGET, "--mode", "apply",
        *(arg for pair in options.items() for arg in pair), env=fake_path(tmp_path), cwd=tmp_path,
    )

    assert result.returncode == 1, report
    assert report["ready"] is False
    assert [row["id"] for row in report["blockers"]] == [blocker]


def test_host_managed_bot_cannot_use_a_local_target_at_the_same_time(tmp_path):
    result = subprocess.run(
        [sys.executable, "-I", str(PREFLIGHT), *BOT_TARGET, "--target", str(tmp_path), "--mode", "apply", "--json"],
        capture_output=True, text=True, cwd=tmp_path,
    )

    assert result.returncode == 2
    assert "not allowed with argument" in result.stderr
    assert result.stdout == ""


def test_local_preflight_still_requires_a_directory(tmp_path):
    target = tmp_path / "target"
    result, report = run_json(
        PREFLIGHT, "--target", target, "--mode", "apply", "--effect", "write-record=grant:write@1",
        cwd=tmp_path,
    )

    assert result.returncode == 1, report
    assert [row["id"] for row in report["blockers"]] == ["target-missing"]
    assert not target.exists()


def test_missing_node_and_npx_block_an_apply_install_without_writing(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    env = fake_path(tmp_path)
    before = snapshot(tmp_path)

    result, report = run_json(
        PREFLIGHT,
        "--target", target,
        "--mode", "apply",
        "--effect", "install-upstream=grant:install@1",
        "--requires-tool", "node",
        "--requires-tool", "npx",
        env=env,
    )

    assert result.returncode == 1
    missing = {row["tool"] for row in report["blockers"] if row["id"] == "missing-tool"}
    assert missing == {"node", "npx"}
    assert all("install-upstream" in row["needed_for"] for row in report["blockers"] if row["id"] == "missing-tool")
    assert snapshot(tmp_path) == before


def test_apply_without_the_effect_grant_stops_before_the_operation(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    env = fake_path(tmp_path)

    result, report = run_json(
        PREFLIGHT,
        "--target", target,
        "--mode", "apply",
        "--effect", "install-upstream",
        env=env,
    )

    assert result.returncode == 1
    assert "missing-effect-grant" in {row["id"] for row in report["blockers"]}
    assert not list(target.iterdir())


@pytest.mark.parametrize(("evidence", "expected_exit"), [
    pytest.param(None, 1, id="missing"),
    pytest.param("", 1, id="empty"),
    pytest.param("   ", 1, id="spaces"),
    pytest.param("\t\n", 1, id="tab-and-newline"),
    pytest.param("evidence:fixture-writer@1", 0, id="usable"),
])
def test_local_apply_writer_reference(monkeypatch, capsys, evidence, expected_exit):
    def fixture_target(args, report):
        report["target"] = args.target
        report["signals"].append({"id": "external-writer-candidate"})
        return True

    main = runpy.run_path(str(PREFLIGHT))["main"]
    monkeypatch.setitem(main.__globals__, "inspect_local_target", fixture_target)
    argv = [
        str(PREFLIGHT), "--target", "/fixture/setup", "--mode", "apply",
        "--effect", "write-record=grant:fixture@1", "--json",
    ]
    if evidence is not None:
        argv.extend(["--writer-evidence", evidence])
    monkeypatch.setattr(sys, "argv", argv)

    exit_code = main()
    report = json.loads(capsys.readouterr().out)
    assert exit_code == expected_exit, report
    assert report["ready"] is (expected_exit == 0)
    expected_blockers = ["external-writer-unverified"] if expected_exit else []
    assert [blocker["id"] for blocker in report["blockers"]] == expected_blockers


def test_deploy_overwrite_task_blocks_apply_until_writer_evidence_exists(tmp_path):
    target = tmp_path / "deploy-copy"
    target.mkdir()
    cron_line = f"0 * * * * cd {target} && git reset --hard origin/main\\n"
    env = fake_path(tmp_path, crontab=cron_line)
    before = snapshot(tmp_path)

    result, report = run_json(
        PREFLIGHT,
        "--target", target,
        "--mode", "apply",
        "--effect", "write-record=grant:write@1",
        env=env,
    )

    assert result.returncode == 1
    assert "external-writer-unverified" in {row["id"] for row in report["blockers"]}
    assert "external-writer-candidate" in {row["id"] for row in report["signals"]}
    assert snapshot(tmp_path) == before

    result, report = run_json(
        PREFLIGHT,
        "--target", target,
        "--mode", "apply",
        "--effect", "write-record=grant:write@1",
        "--writer-evidence", "evidence:no-overwrite-writer@1",
        env=env,
    )
    assert result.returncode == 0, report
    assert report["ready"] is True
    assert snapshot(tmp_path) == before


def make_detached_checkout(root):
    root.mkdir()
    subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "fixture@example.com"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "Fixture"], cwd=root, check=True)
    (root / "file").write_text("x", encoding="utf-8")
    subprocess.run(["git", "add", "file"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "one"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "checkout", "--detach", "HEAD"], cwd=root, check=True, capture_output=True)


def test_detached_head_is_a_review_signal_not_a_deploy_verdict(tmp_path):
    target = tmp_path / "checkout"
    make_detached_checkout(target)
    env = fake_path(tmp_path)

    inspect_result, inspect_report = run_json(
        PREFLIGHT, "--target", target, "--mode", "inspect", env=env,
    )
    assert inspect_result.returncode == 0
    signal_ids = {row["id"] for row in inspect_report["signals"]}
    assert "detached-head" in signal_ids
    assert all(row["id"] != "deployed-checkout" for row in inspect_report["signals"])

    apply_result, apply_report = run_json(
        PREFLIGHT,
        "--target", target,
        "--mode", "apply",
        "--effect", "write-record=grant:write@1",
        env=env,
    )
    assert apply_result.returncode == 1
    assert "target-role-unverified" in {row["id"] for row in apply_report["blockers"]}

    evidenced_result, evidenced_report = run_json(
        PREFLIGHT,
        "--target", target,
        "--mode", "apply",
        "--effect", "write-record=grant:write@1",
        "--target-role-evidence", "evidence:real-work-checkout@1",
        env=env,
    )
    assert evidenced_result.returncode == 0, evidenced_report


def scoped_library_request(question):
    return {
        "question": question,
        "consumer_ref": "consumer:docs-reviewer",
        "scope_ref": "library-scope:docs",
        "store_ref": "store:docs@1",
        "target": "core",
        "pin_ref": "catalog:docs@4",
    }


def scoped_library_read(question):
    return dict(scoped_library_request(question), status="empty", evidence_ref=f"read:{question}@1")


def outcome(path, confirmation="confirm:batch@1", *, status="settled"):
    result = {
        "path": path,
        "status": status,
        "decision_ref": f"decision:{path}@1",
        "confirmation_ref": confirmation,
        "checkpoint_ref": f"checkpoint:{path}@1",
    }
    if status == "settled":
        question = f"What is reusable for {path}?"
        result["library_requests"] = [scoped_library_request(question)]
        result["library_reads"] = [scoped_library_read(question)]
    return result


def base_record():
    return {
        "version": 1,
        "transition": "design-ready",
        "scope_ref": "scope:docs",
        "decision_ref": "decision:docs-guidance@2",
        "branch_outcomes": [
            *(outcome(path) for path in MAIN_BRANCHES),
            *(outcome(path, status=status) for path, status in PASS_TWO_BRANCHES.items()),
        ],
        "confirmations": [
            {"ref": "confirm:batch@1", "covered_paths": [*MAIN_BRANCHES, *PASS_TWO_BRANCHES]},
        ],
    }


def prepare_handoff():
    return {
        "version": 1,
        "operation": "prepare",
        "request": "Set up guidance for the docs repository.",
        "scope_ref": "scope:docs",
        "decision_ref": "decision:docs-guidance@2",
        "acceptance": ["The selected reader can locate the documentation guidance."],
        "dependency_refs": [],
        "needed_route_refs": ["route:to-spec@1", "route:to-tickets@1"],
    }


def write_record(tmp_path, record):
    path = tmp_path / "transition.json"
    original = json.dumps(record, indent=2)
    path.write_text(original, encoding="utf-8")
    return path, original


def test_design_ready_accepts_branch_specific_confirmations(tmp_path):
    path, original = write_record(tmp_path, base_record())
    result = run(TRANSITION, path)
    assert result.returncode == 0, result.stderr
    assert path.read_text(encoding="utf-8") == original


def test_route_evidence_stays_out_of_the_branch_outcome_row(tmp_path):
    record = base_record()
    row = next(
        item for item in record["branch_outcomes"] if item["path"] == "Capabilities / Skills"
    )
    row["route_mode"] = "pinned-instruction-read"
    row["route_evidence"] = {
        "exact_file_path": "skills/discovery/skill-discovery/SKILL.md",
        "pinned_revision": "833b1cac8af7ad245df65dcd2072839572010008",
        "caller": "harness-setup",
        "read_result": "read:skills-topic@1",
    }
    path, original = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert "unexpected fields: route_evidence, route_mode" in result.stderr
    assert path.read_text(encoding="utf-8") == original


@pytest.mark.parametrize(("field", "value", "diagnostic"), [
    ("path", ["Capabilities"], "branch_outcomes[2].path must be a Harness discovery branch name"),
    ("path", {"name": "Capabilities"}, "branch_outcomes[2].path must be a Harness discovery branch name"),
    ("path", "Capabilities / Unknown", "branch_outcomes[2].path is not a Harness discovery branch"),
    ("confirmation_ref", ["confirm:batch@1"], "branch_outcomes[2].confirmation_ref must be a reference"),
    ("confirmation_ref", {"ref": "confirm:batch@1"}, "branch_outcomes[2].confirmation_ref must be a reference"),
    ("confirmation_ref", "confirm:other@1", "confirmation confirm:other@1 does not cover exact branch"),
    ("ref", ["confirm:batch@1"], "confirmations[0].ref must be a reference"),
    ("ref", {"id": "confirm:batch@1"}, "confirmations[0].ref must be a reference"),
])
def test_wrong_field_types_are_named_without_a_traceback(tmp_path, field, value, diagnostic):
    record = base_record()
    row = record["confirmations"][0] if field == "ref" else record["branch_outcomes"][2]
    row[field] = value
    path, original = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert diagnostic in result.stderr
    assert "Traceback" not in result.stderr
    assert all(line.startswith("invalid transition: ") for line in result.stderr.splitlines())
    assert path.read_text(encoding="utf-8") == original


@pytest.mark.parametrize(("case", "exit_code", "diagnostic"), [
    ("empty", 0, ""),
    ("matches", 0, ""),
    ("omitted", 1, "missing scoped Library read evidence"),
    ("no-lookup", 1, "missing scoped Library read evidence"),
    ("no-request", 1, ".library_requests must record"),
    ("duplicate-request", 1, "duplicates a scoped Library request"),
    ("duplicate-result", 1, "duplicates a scoped Library result"),
    ("wrong-bound-store", 1, "store_ref does not match the scoped Library request"),
    ("wrong-bound-pin", 1, "pin_ref does not match the scoped Library request"),
    ("no-pin", 1, "pin_ref"),
    ("no-store", 1, "store_ref"),
    ("no-result", 1, "evidence_ref"),
    ("unavailable", 1, "Library-dependent"),
    ("unconfigured", 1, "Library-dependent"),
    ("unavailable-independent", 0, ""),
    ("unconfigured-independent", 0, ""),
    ("pack-unavailable", 1, "Library-dependent"),
    ("pack-independent", 0, ""),
    ("deferred-blocker", 0, ""),
    ("current-reuse", 0, ""),
    ("unverified-reuse", 1, "current_check_ref"),
    ("self-proving-reuse", 1, "current_check_ref"),
    ("stale-pin", 1, "pin_ref"),
    ("foreign-store", 1, "store_ref"),
    ("foreign-scope", 1, "scope_ref"),
    ("foreign-consumer", 1, "consumer_ref"),
    ("other-question", 1, "question"),
    ("core-for-pack", 1, "target"),
])
def test_discovery_library_evidence(tmp_path, case, exit_code, diagnostic):
    record = base_record()
    branch = next(row for row in record["branch_outcomes"] if row["path"] == "Guidance & knowledge")
    question = "Which reviewer guidance is reusable?"
    request = scoped_library_request(question)
    read = scoped_library_read(question)
    branch["library_requests"] = [request]
    branch["library_reads"] = [read]
    if case == "matches":
        read.update(status="matches", evidence_ref="read:effective-review-guide@1")
    elif case == "omitted":
        del branch["library_reads"]
    elif case == "no-lookup":
        branch["library_reads"].clear()
    elif case == "no-request":
        del branch["library_requests"]
    elif case == "duplicate-request":
        branch["library_requests"].append(dict(request))
    elif case == "duplicate-result":
        branch["library_reads"].append(dict(read, status="matches", evidence_ref="read:contradicts-empty@1"))
    elif case in ("wrong-bound-store", "wrong-bound-pin"):
        read["store_ref" if case == "wrong-bound-store" else "pin_ref"] = "different"
    elif case in ("no-pin", "no-store", "no-result"):
        del read[{"no-pin": "pin_ref", "no-store": "store_ref", "no-result": "evidence_ref"}[case]]
    elif case.startswith(("unavailable", "unconfigured")):
        status = case.split("-")[0]
        read.update(status=status, evidence_ref=f"binding:{status}@1")
        if status == "unconfigured":
            del request["store_ref"]
            del read["store_ref"]
            del read["pin_ref"]
        if case.endswith("-independent"):
            read["independence_ref"] = "evidence:local-guidance-precedence@1"
    elif case.startswith("pack-"):
        pack_request = dict(
            request, question="Is a reviewer verification method available?", target="method-pack",
            pin_ref="pack-binding:review-methods@2",
        )
        branch["library_requests"].append(pack_request)
        pack_read = dict(pack_request, status="unavailable", evidence_ref="pack:binding-blocked@1")
        if case == "pack-independent":
            pack_read["independence_ref"] = "evidence:local-guidance-precedence@1"
        branch["library_reads"].append(pack_read)
    elif case == "deferred-blocker":
        branch.update(status="deferred", deferral_ref="deferral:guidance@1", revisit_ref="revisit:guidance@1")
        read.update(status="unavailable", evidence_ref="binding:access-blocked@1")
    elif case != "empty":
        read["reuse"] = {"read": dict(read), "current_check_ref": "read:guidance-reopened@2"}
        if case == "unverified-reuse":
            del read["reuse"]["current_check_ref"]
        elif case == "self-proving-reuse":
            read["reuse"]["current_check_ref"] = read["evidence_ref"]
        elif case != "current-reuse":
            field = {
                "stale-pin": "pin_ref", "foreign-store": "store_ref", "foreign-scope": "scope_ref",
                "foreign-consumer": "consumer_ref", "other-question": "question", "core-for-pack": "target",
            }[case]
            read["reuse"]["read"][field] = "method-pack" if field == "target" else "different"

    path, original = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    print(f"{case}: exit {result.returncode}; {(result.stdout + result.stderr).strip()}")
    assert result.returncode == exit_code
    if diagnostic:
        assert diagnostic in result.stderr
        assert all(line.startswith("invalid transition: branch_outcomes[1]") for line in result.stderr.splitlines())
    else:
        assert "design-ready transition record is complete" in result.stdout
    assert path.read_text(encoding="utf-8") == original


@pytest.mark.parametrize("child", PASS_TWO_BRANCHES)
def test_design_ready_rejects_child_missing_from_outcomes_and_confirmations(tmp_path, child):
    record = base_record()
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 0, result.stderr

    record["branch_outcomes"] = [row for row in record["branch_outcomes"] if row["path"] != child]
    record["confirmations"][0]["covered_paths"].remove(child)
    path, original = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert f"missing branch outcome for {child}" in result.stderr
    assert path.read_text(encoding="utf-8") == original


@pytest.mark.parametrize("parent_status", ["deferred", "not-applicable"])
def test_design_ready_allows_children_to_be_skipped_with_their_parent(tmp_path, parent_status):
    record = base_record()
    parent = next(row for row in record["branch_outcomes"] if row["path"] == "Coordination")
    parent["status"] = parent_status
    if parent_status == "deferred":
        parent.update(deferral_ref="deferral:coordination@1", revisit_ref="revisit:coordination@1")
    for child in PASS_TWO_BRANCHES:
        if child.startswith("Coordination / "):
            record["branch_outcomes"] = [row for row in record["branch_outcomes"] if row["path"] != child]
            record["confirmations"][0]["covered_paths"].remove(child)
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 0, result.stderr

    child = "Coordination / Workflows"
    record["confirmations"][0]["covered_paths"].append(child)
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert f"missing branch outcome for confirmed child branch {child}" in result.stderr


def test_design_ready_rejects_a_missing_branch_decision(tmp_path):
    record = base_record()
    missing = record["branch_outcomes"].pop(2)["path"]
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert missing in result.stderr
    assert "missing branch outcome" in result.stderr


def test_blanket_confirmation_does_not_close_an_unlisted_branch(tmp_path):
    record = base_record()
    record["confirmations"][0]["covered_paths"].remove("Capabilities")
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert "Capabilities" in result.stderr
    assert "confirmation" in result.stderr


def test_prepare_requires_the_prepare_handoff(tmp_path):
    record = base_record()
    record["transition"] = "prepare"
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert "handoffs.prepare" in result.stderr

    record["handoffs"] = {"prepare": prepare_handoff()}
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 0, result.stderr


def verified_record():
    record = base_record()
    ticket = {"instance": "local:docs-work-records", "namespace": "harness:docs", "id": "ticket:docs-guidance", "revision": 1}
    record.update({
        "transition": "verified",
        "handoffs": {
            "prepare": prepare_handoff(),
            "publish": {
                "version": 1,
                "operation": "publish",
                "draft_ref": "draft:docs-guidance@3",
                "target": {"instance": "local:docs-work-records", "namespace": "harness:docs", "role": "harness"},
                "work_id": "work:docs-guidance",
                "grant_ref": "grant:docs-guidance-publish@1",
            },
            "execute": {
                "version": 1,
                "operation": "execute",
                "request_ref": "request:docs-guidance@1",
                "scope_ref": "scope:docs",
                "decision_ref": "decision:docs-guidance@2",
                "ticket_ref": ticket,
                "assignment_ref": "assignment:docs-guidance@1",
                "route_ref": "route:harness-project-implement@1",
                "effect_ref": "effect:write-docs-guidance@1",
                "expected_target_revision": 4,
            },
            "result": {
                "version": 1,
                "operation": "result",
                "assignment_ref": "assignment:docs-guidance@1",
                "target_ref": "target:docs-guidance",
                "target_revision": 5,
                "effect_id": "effect:write-docs-guidance@1",
                "outcome": "Applied",
                "receipt_ref": "receipt:docs-guidance@1",
                "verification_refs": ["evidence:docs-guidance-check@1"],
                "evidence_refs": ["evidence:docs-guidance-diff@1"],
                "next_step": "Close under close authority.",
            },
        },
        "acceptance_evidence": [
            {"acceptance_ref": "acceptance:reader-can-locate@1", "evidence_ref": "evidence:docs-guidance-check@1"},
        ],
        "close_authority_ref": "grant:close-docs-guidance@1",
    })
    return record


def test_verified_requires_applied_result_evidence_and_close_authority(tmp_path):
    record = verified_record()
    path, original = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 0, result.stderr
    assert path.read_text(encoding="utf-8") == original

    for mutate, expected in [
        (lambda r: r["handoffs"]["result"].update(outcome="Unknown"), "outcome"),
        (lambda r: r.pop("close_authority_ref"), "close_authority_ref"),
        (lambda r: r.update(acceptance_evidence=[]), "acceptance_evidence"),
        (lambda r: r["handoffs"].pop("execute"), "handoffs.execute"),
    ]:
        bad = verified_record()
        mutate(bad)
        path, _ = write_record(tmp_path, bad)
        result = run(TRANSITION, path)
        assert result.returncode == 1
        assert expected in result.stderr


def test_transition_checker_rejects_mismatched_scope_or_assignment(tmp_path):
    record = verified_record()
    record["handoffs"]["execute"]["assignment_ref"] = "assignment:other@1"
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert "assignment_ref" in result.stderr

    record = verified_record()
    record["handoffs"]["prepare"]["scope_ref"] = "scope:other"
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert "scope_ref" in result.stderr


def test_confirmed_child_branch_requires_its_own_outcome(tmp_path):
    record = base_record()
    record["branch_outcomes"] = [
        row for row in record["branch_outcomes"] if row["path"] != "Capabilities / Skills"
    ]
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert "confirmed child branch" in result.stderr


def test_transition_checker_does_not_write_bytecode(tmp_path):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    shutil.copy2(TRANSITION, scripts / TRANSITION.name)
    shutil.copy2(TRANSITION.with_name("check-stage-handoff"), scripts / "check-stage-handoff")
    path, _ = write_record(tmp_path, base_record())
    env = os.environ.copy()
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    result = subprocess.run(
        [sys.executable, "-I", str(scripts / TRANSITION.name), str(path)],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    assert not (scripts / "__pycache__").exists()


def test_writer_scan_checks_both_supplied_symlink_and_resolved_target(tmp_path):
    real = tmp_path / "real-target"
    real.mkdir()
    link = tmp_path / "linked-target"
    link.symlink_to(real, target_is_directory=True)
    cron_line = f"0 * * * * cd {link} && git reset --hard origin/main\\n"
    env = fake_path(tmp_path, crontab=cron_line)
    result, report = run_json(
        PREFLIGHT,
        "--target", link,
        "--mode", "apply",
        "--effect", "write-record=grant:write@1",
        env=env,
    )
    assert result.returncode == 1
    assert "external-writer-unverified" in {row["id"] for row in report["blockers"]}


def test_verified_rejects_execution_ticket_from_another_harness_namespace(tmp_path):
    record = verified_record()
    record["handoffs"]["execute"]["ticket_ref"]["namespace"] = "harness:other"
    path, _ = write_record(tmp_path, record)
    result = run(TRANSITION, path)
    assert result.returncode == 1
    assert "ticket_ref.namespace" in result.stderr


def test_relative_dot_target_does_not_match_unrelated_dotted_filenames(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    cron_line = "0 * * * * cd /opt/other && python3 cache.db-cleanup.py\\n"
    env = fake_path(tmp_path, crontab=cron_line)
    result, report = run_json(
        PREFLIGHT,
        "--target", ".",
        "--mode", "apply",
        "--effect", "write-record=grant:write@1",
        env=env,
        cwd=project,
    )
    assert result.returncode == 0, report
    assert "external-writer-candidate" not in {row["id"] for row in report["signals"]}


def test_home_relative_cron_writer_is_detected_for_a_home_project(tmp_path):
    home = tmp_path / "home"
    project = home / "project"
    project.mkdir(parents=True)
    cron_line = "0 * * * * cd project && python3 deploy.py\n"
    env = fake_path(tmp_path, crontab=cron_line)
    result, report = run_json(
        PREFLIGHT,
        "--target", project,
        "--mode", "apply",
        "--effect", "write-record=grant:write@1",
        env=env,
    )
    assert result.returncode == 1
    assert "external-writer-unverified" in {row["id"] for row in report["blockers"]}
