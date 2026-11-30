"""Structural guard for Guidance's authority output, not a host behavior test."""

from conftest import ROOT


def test_guidance_requires_evidence_before_naming_an_authority():
    topic = ROOT / "skills/discovery/guidance-discovery/SKILL.md"
    instructions = " ".join(topic.read_text(encoding="utf-8").split())

    assert "Return the authoritative entry point" not in instructions
    assert "If you can verify precedence for this consumer, cite the authoritative entry point" in instructions
    assert "its scope, and the evidence for precedence" in instructions
    assert "Propose one check that would confirm the consumer follows it" in instructions
    assert "Otherwise, report authority as unknown" in instructions
    assert "Cite the available sources and say what evidence is missing or conflicting" in instructions
    assert "do not name a winner" in instructions
