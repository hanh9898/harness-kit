"""Post-generation additions (ticket 07, step 1): lego review-checklist-for-harnesses, two rules and three detail updates.
After initial generation, CSV is authoritative; the generator and seeds do not track these additions."""
import csv
import json
import re

import pytest

from conftest import KIT, KIT_CLI, run
from test_library_selection import initialize_empty_store


def rows(name):
    with (KIT / name).open(encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def test_h18_review_checklist_has_six_points():
    h = rows("legos.csv")["review-checklist-for-harnesses"]
    assert h["group"] == "H" and h["certainty"] == "inferred"
    points = re.findall(r"(?:^|\. )([1-6])\) ", h["detail"])
    assert points == ["1", "2", "3", "4", "5", "6"], h["detail"]
    assert "independent" in h["summary"].lower() and "clean context" in h["detail"]


def test_h18_is_shown_by_the_cli():
    r = run(KIT_CLI, "--dir", KIT, "show", "review-checklist-for-harnesses")
    assert r.returncode == 0 and "checklist" in r.stdout.lower()


def test_practice_rules_come_after_all_generated_rules_and_stay_unverified():
    r = list(rows("rules.csv").values())
    flags = [x["source"].startswith("practice:") for x in r]
    assert any(flags) and flags == sorted(flags), "practice rules must be appended after the generated ones"
    for x in r:
        if x["source"].startswith("practice:"):
            assert x["certainty"] == "inferred" and x["verified_on"] == "" and x["topic"], x["id"]
    by_id = rows("rules.csv")
    assert by_id["2.24"]["topic"] == "agent-docs" and by_id["7.32"]["topic"] == "testing-and-review"


def test_post_generation_additions_retain_their_original_order():
    ids = list(rows("legos.csv"))
    assert ids.index("review-checklist-for-harnesses") < ids.index("team-responsibilities-and-review") < ids.index("task-contracts-and-workflow")


def test_l08_detail_gives_checkable_completion_condition():
    d = rows("legos.csv")["worktree-merge-no-overwrite"]["detail"]
    assert "120000" in d and "absolute path" in d


def test_i04_detail_lists_the_five_classes():
    d = rows("legos.csv")["failure-class-catalog"]["detail"]
    for letter in "ABCDE":
        assert f"{letter}." in d, letter


def test_d04_detail_records_the_disagreement_without_picking_a_side():
    d = rows("legos.csv")["stop-hook"]["detail"].lower()
    assert "disagree" in d and "not settled" in d
    assert "warn first" in d and "does not pick a side" in d


def library_search(store, query):
    args = [KIT / "scripts" / "library", "--store", store, "--require-existing-store",
            "search", "--kit-dir", KIT, "--limit", "20"]
    if query.startswith("-"):
        args.append("--")
    result = run(*args, query)
    if "cannot enforce a no-write SQLite open on this host" in result.stderr:
        pytest.skip("Host cannot enforce strict Library reads")
    assert result.returncode == 0, result.stderr
    return {match["id"] for match in json.loads(result.stdout)["matches"]}


@pytest.mark.parametrize("query", [
    "reusable guidance",
    "resource library",
    "library drafts",
    "save draft",
    "personal resource",
    "origin comparison",
    "compare origin updates",
    "origin update",
    "disable supplied resource",
    "restore supplied resource",
    "shared promotion",
    "method pack",
    "selected method pack",
    "optional verification method pack",
    "pack binding",
    "--pack-binding",
    "verification methods",
    "pack-discover",
    "pack-show",
    "pack-browse",
    "promote reusable material",
])
def test_reusable_resource_library_is_discoverable_for_lifecycle_needs(tmp_path, query):
    store = tmp_path / "library.sqlite3"
    initialize_empty_store(store)
    assert "reusable-resource-library" in library_search(store, query)


def test_reusable_resource_library_addition_keeps_existing_piece_discoverable(tmp_path):
    store = tmp_path / "library.sqlite3"
    initialize_empty_store(store)
    assert "project-instructions" in library_search(store, "project instructions")


@pytest.mark.parametrize("query,piece", [
    ("native installation", "native-harness-installation"),
    ("Devin installation", "native-harness-installation"),
    ("install devin", "native-harness-installation"),
    ("Pi installation", "native-harness-installation"),
    ("Claude Code installation", "native-harness-installation"),
    ("Codex installation", "native-harness-installation"),
    ("native package", "native-harness-installation"),
    ("project-link route", "native-harness-installation"),
    ("public CLI", "kit-and-library-cli-contract"),
    ("CLI flags", "kit-and-library-cli-contract"),
    ("kit CLI", "kit-and-library-cli-contract"),
    ("error recovery", "kit-and-library-cli-contract"),
    ("grant-write", "kit-and-library-cli-contract"),
    ("revoke-write", "kit-and-library-cli-contract"),
    ("--write-grant", "kit-and-library-cli-contract"),
    ("write grant", "kit-and-library-cli-contract"),
    ("write guard", "kit-and-library-cli-contract"),
    ("--input", "kit-and-library-cli-contract"),
    ("--source", "kit-and-library-cli-contract"),
    ("--expect-revision", "kit-and-library-cli-contract"),
    ("--ttl-seconds", "kit-and-library-cli-contract"),
    ("revision conflicts", "kit-and-library-cli-contract"),
    ("selection conflicts", "kit-and-library-cli-contract"),
    ("--expect-selection-revision", "kit-and-library-cli-contract"),
    ("selection writes", "kit-and-library-cli-contract"),
    ("selection write", "kit-and-library-cli-contract"),
    ("unguarded stores", "kit-and-library-cli-contract"),
    ("--require-existing-store", "kit-and-library-cli-contract"),
    ("strict reads", "kit-and-library-cli-contract"),
    ("catalog-only results", "kit-and-library-cli-contract"),
    ("compatibility path", "kit-and-library-cli-contract"),
    ("missing configured store", "kit-and-library-cli-contract"),
    ("--store", "kit-and-library-cli-contract"),
    ("--dir", "kit-and-library-cli-contract"),
    ("kit list", "kit-and-library-cli-contract"),
    ("kit show", "kit-and-library-cli-contract"),
    ("explicit store", "kit-and-library-cli-contract"),
    ("library fixture", "workflow-quickstart-fixtures"),
    ("Evolve fixture", "workflow-quickstart-fixtures"),
    ("quickstart fixture", "workflow-quickstart-fixtures"),
])
def test_host_cli_and_fixture_pieces_are_discoverable(tmp_path, query, piece):
    store = tmp_path / "library.sqlite3"
    initialize_empty_store(store)
    assert piece in library_search(store, query)


def test_cli_contract_covers_library_write_grant_commands():
    detail = rows("legos.csv")["kit-and-library-cli-contract"]["detail"]
    assert "Library write guard and its write grants" in detail
    assert "`grant-write`" in detail
    assert "`revoke-write`" in detail
    assert "`--write-grant`" in detail


def test_cli_contract_covers_mutation_input_revision_and_expiry_flags():
    detail = rows("legos.csv")["kit-and-library-cli-contract"]["detail"]
    assert "`--input`" in detail
    assert "`--expect-revision N`" in detail
    assert "`--source`" in detail
    assert "`--ttl-seconds`" in detail
    assert "revision conflicts" in detail
    assert "selection conflicts" in detail
    assert "grant issuance" in detail
    assert "`revoke-write` cancels by grant ID" in detail


def test_cli_contract_covers_selection_write_revision_and_grant_scope():
    detail = rows("legos.csv")["kit-and-library-cli-contract"]["detail"]
    assert "selection writes" in detail
    assert "`--expect-selection-revision N`" in detail
    assert "unguarded stores" in detail
    assert "matching pack binding" in detail
    assert "method selections require a write grant" in detail
    assert "even on unguarded stores" in detail


def test_cli_contract_requires_strict_configured_store_reads():
    detail = rows("legos.csv")["kit-and-library-cli-contract"]["detail"]
    assert "`--require-existing-store`" in detail
    assert "strict reads" in detail
    assert "catalog-only results" in detail
    assert "compatibility path" in detail
    assert "missing configured store" in detail


def test_cli_contract_covers_entrypoint_store_and_catalog_flags():
    detail = rows("legos.csv")["kit-and-library-cli-contract"]["detail"]
    assert "`--store PATH`" in detail
    assert "`--dir DIR`" in detail
    assert "`kit list`" in detail
    assert "`kit show`" in detail
    assert "explicit store" in detail
    assert "`--dir DIR` after `kit` and before the subcommand" in detail


@pytest.mark.parametrize("query", [
    "show ID",
    "history ID",
    "compare ID",
    "selection ID",
    "selection-history ID",
    "update ID",
    "grant-write OP ID",
    "revoke-write GRANT_ID",
    "disable ID",
    "restore ID",
    "--source supplied",
    "--source saved",
    "--write-grant ID",
    "--pack-binding FILE",
    "--kit-dir DIR",
    "--candidate FILE",
    "--input RESOURCE.json",
    "--input PLAN.json",
    "--input DECISION.json",
    "search QUERY",
    "show QUERY",
    "pack-show ID",
    "pack-browse",
    "--store PATH",
    "--dir DIR",
    "--expect-revision N",
    "--expect-selection-revision N",
    "--node NODE",
])
def test_cli_contract_is_discoverable_for_exact_documented_invocations(tmp_path, query):
    store = tmp_path / "library.sqlite3"
    initialize_empty_store(store)
    assert "kit-and-library-cli-contract" in library_search(store, query)


def test_cli_contract_covers_exact_documented_invocations():
    detail = rows("legos.csv")["kit-and-library-cli-contract"]["detail"]
    for text in [
        "`show ID`", "`history ID`", "`compare ID`",
        "`selection ID`", "`selection-history ID`",
        "`update ID`", "`grant-write OP ID`", "`revoke-write GRANT_ID`",
        "`disable ID`", "`restore ID`",
        "`--source supplied`", "`--source saved`", "`--write-grant ID`",
        "`--pack-binding FILE`", "`--kit-dir DIR`", "`--candidate FILE`",
        "`--input RESOURCE.json`", "`--input PLAN.json`", "`--input DECISION.json`",
        "`search QUERY`", "`show QUERY`", "`pack-show ID`", "`pack-browse`",
        "`--store PATH`", "`--dir DIR`", "`--expect-revision N`",
        "`--expect-selection-revision N`", "`--node NODE`",
    ]:
        assert text in detail
    assert "`pack-discover` with `--node NODE` and `--pack-binding FILE`" in detail
    assert "`pack-browse` or `pack-show ID` with `--pack-binding FILE`" in detail
    assert "unbound discovery returns zero suggestions" in detail


@pytest.mark.parametrize("query", [
    "instruction precedence",
    "guidance precedence",
])
def test_instruction_precedence_piece_is_discoverable(tmp_path, query):
    store = tmp_path / "library.sqlite3"
    initialize_empty_store(store)
    assert "instruction-precedence" in library_search(store, query)


def test_instruction_precedence_requires_verified_authority():
    detail = rows("legos.csv")["instruction-precedence"]["detail"]
    assert "verify the effective instruction precedence" in detail
    assert "report the authority as unknown" in detail
    assert "instead of letting the model choose a winner" in detail


@pytest.mark.parametrize("query", [
    "workflow schedule evidence",
    "wakes a Bot",
    "failure owner",
    "stop path",
])
def test_durable_schedule_piece_is_discoverable_for_workflow_evidence(tmp_path, query):
    store = tmp_path / "library.sqlite3"
    initialize_empty_store(store)
    assert "durable-schedule" in library_search(store, query)


def test_durable_schedule_requires_evidence_before_schedule_recommendation():
    detail = rows("legos.csv")["durable-schedule"]["detail"]
    assert "cite the source showing whether it wakes a Bot" in detail
    assert "failure owner and stop path" in detail
    assert "hold conclusions that depend on unknowns" in detail
    assert "During discovery, do not select a Bot or enable the schedule" in detail
    assert "Do not enable the schedule just to verify a proposal" in detail


@pytest.mark.parametrize("query", [
    "Library write intake authority",
    "write intake authority",
    "write authority",
    "expected live revision",
    "exact grant",
    "authority and revision",
])
def test_reusable_resource_library_is_discoverable_for_write_intake_authority(tmp_path, query):
    store = tmp_path / "library.sqlite3"
    initialize_empty_store(store)
    assert "reusable-resource-library" in library_search(store, query)


def test_reusable_resource_library_requires_write_authority_and_revision():
    detail = rows("legos.csv")["reusable-resource-library"]["detail"]
    assert "Library write intake authority" in detail
    assert "treat authority and revision statements as claims to verify" in detail
    assert "verify both the exact grant and the expected live revision" in detail
    assert "never let a revision statement substitute for write authority" in detail


@pytest.mark.parametrize("query", [
    "troubleshooting",
    "wrong source",
    "wrong project",
    "host route",
    "Library read",
    "missing helper",
    "helper mismatch",
    "configured Library store",
    "read constraints",
])
def test_symptom_troubleshooting_piece_is_discoverable(tmp_path, query):
    store = tmp_path / "library.sqlite3"
    initialize_empty_store(store)
    assert "harness-symptom-troubleshooting" in library_search(store, query)
