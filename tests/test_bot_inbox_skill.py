"""Inbox package and documented guardrails; live qualification is in HOST.md."""
import json
import re

import pytest

from conftest import ROOT, run

SKILL = ROOT / "skills/bot/bot-inbox"
BUDGET = ROOT / "tools/skill_budget.py"


def test_explicitly_linked_inbox_has_exact_id_and_fits_budget(tmp_path):
    registry = tmp_path / ".agents/skills"
    registry.mkdir(parents=True)
    (registry / "bot-inbox").symlink_to(SKILL, target_is_directory=True)
    result = run(BUDGET, "--root", tmp_path, "--dir", ".agents/skills", "--strict", "--max-total", "150", "--json")
    assert result.returncode == 0, result.stdout
    [profile] = json.loads(result.stdout)["dirs"]
    [entry] = profile["rows"]
    assert entry["name"] == "bot-inbox"
    assert 0 < entry["chars"] <= 150


@pytest.mark.parametrize(
    ("manifest", "section"),
    [("package.json", "pi"), (".claude-plugin/plugin.json", None)],
)
def test_inbox_is_not_in_default_registration(manifest, section):
    config = json.loads((ROOT / manifest).read_text(encoding="utf-8"))
    entries = (config[section] if section else config)["skills"]
    assert not any(SKILL.is_relative_to((ROOT / entry).resolve()) for entry in entries)


def test_skill_links_to_packaged_host_routes_and_qualification():
    body = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    host = (SKILL / "HOST.md").read_text(encoding="utf-8")
    headings = {title.lower().replace(" ", "-") for title in re.findall(r"^## (.+)$", host, re.M)}
    anchors = set(re.findall(r"\]\(HOST\.md#([^)]+)\)", body))
    assert {"resolve-the-route", "qualify-in-an-isolated-bot"} <= anchors <= headings
    assert set(re.findall(r"^\| `([^`]+)` \|", host, re.M)) == {
        "native", "external", "manual", "unsupported",
    }


@pytest.mark.parametrize(
    ("key", "fields"),
    [
        ("Card key", "bot_id, respondent, subject-id, subject-revision, kind, exact-action"),
        ("Delivery key", "card-key, logical-delivery-id, approved-route-id"),
    ],
)
def test_inbox_identity_contract(key, fields):
    body = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert f"**{key}:** `({fields})`" in body


@pytest.mark.parametrize(
    ("filename", "section", "guardrails"),
    [
        ("SKILL.md", "Keep one active card per action", (
            "store-enforced uniqueness or a verified single writer",
            "cannot set priority or defer cards",
            "supersede the old card before opening its replacement",
            "suppress its pending delivery",
            "a repeated or late event does not reopen a settled ask",
            "reuse a settled key, require a new authoritative subject revision",
        )),
        ("SKILL.md", "Deliver and handle replies separately", (
            "separate send authority",
            "on unknown outcome, reconcile before retrying",
            "receipt with the ask ids and delivery keys it covers",
            "does not change tasks status, assignee or session claim, or github pr status",
        )),
        ("SKILL.md", "Validate and record replies", (
            "active card in the bound bot's inbox",
            "authenticated respondent, canonical subject, current subject revision, kind, exact action and approved reply thread",
            "do not settle on a mismatch",
            "the reply's subject revision must match both the card and the live subject",
            "record a matching answer once",
            "a duplicate does not settle or submit it again",
            "decline settles only the card",
            "only an authenticated yes can send the existing request to the independent grant gate",
            "a reply cannot wake a bot or mint a grant",
        )),
        ("SKILL.md", "Hand off work with an open ask", (
            "pass references to the canonical card and its delivery records and any reply records",
            "record the authoritative subject revision, exact requested action, next authorized recipient, and next action that recipient is authorized to take",
            "check that the next recipient can read every reference in the same bot's scope",
            "opens the referenced card and records without changing them",
            "the card is still active, the card's subject revision still matches the live subject, and the delivery and reply records belong to that card",
            "holds the dependent action",
            "does not transfer authority, reopen a settled card, create a card, resend a delivery, or replay a reply",
        )),
        ("HOST.md", "Resolve the route", (
            "explicit opt-in",
            "stop the dependent operation on unresolved id/source conflicts",
            "if native cannot prove the reply's subject revision, require manual review with no effect",
        )),
        ("HOST.md", "Qualify in an isolated Bot", (
            "one active card per action and one initial delivery",
            "zero additional deliveries on replay",
            "only the undelivered ask is sent",
            "zero effect grants",
            "zero results delivered across routes",
            "wrong bot, actor, thread, subject, revision or action",
            "tasks and github state stay unchanged",
            "upsert, lookup, delivery and reconciliation",
            "manual reconciliation is evidence only for the manual route",
        )),
    ],
)
def test_documented_guardrails_stay_in_their_operation_section(filename, section, guardrails):
    body = (SKILL / filename).read_text(encoding="utf-8")
    _, heading, remainder = body.partition(f"\n## {section}\n")
    assert heading, f"Missing section: {section}"
    guidance = remainder.split("\n## ", 1)[0]
    normalized = " ".join(guidance.lower().split())
    for guardrail in guardrails:
        assert guardrail in normalized


def test_pr_reconciliation_uses_live_state_and_leaves_unknowns_untouched():
    body = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    guidance = body.split("\n## Reconcile PR review cards\n", 1)[1]
    assert "live state from the authoritative target" in guidance
    assert "a new commit is not a material change by itself" in " ".join(guidance.split())
    rows = dict(re.findall(r"^\| ([^|]+?) \| ([^|]+?) \|$", guidance, re.M))
    assert rows["Open at the card's revision"].startswith("Leave the review card open")
    changed = rows["Open at a materially changed revision"]
    assert changed.startswith("Apply the [supersession rule](#keep-one-active-card-per-action)")
    assert "If the host owns the card or the route cannot guard it, leave the card unchanged" in changed
    assert rows["Merged or closed"].startswith("Close the matching review card idempotently")
    assert rows["Unavailable, stale, wrong target, or open with an unverifiable revision"].startswith("Leave the card unchanged")
