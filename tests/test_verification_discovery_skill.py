"""Structural guard for Verification's method-pack node, not a host behavior test."""

from conftest import ROOT


def test_verification_pack_discovery_uses_the_canonical_node():
    topic = ROOT / "skills/discovery/verification-discovery/SKILL.md"
    instructions = " ".join(topic.read_text(encoding="utf-8").split())

    assert "pass this node and confirmed facts" not in instructions
    assert "exact node `Verification & feedback`" in instructions
    assert "Pass only confirmed facts through the existing topic route" in instructions
