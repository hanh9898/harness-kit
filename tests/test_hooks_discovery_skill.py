"""Structural guard for Hooks' evidence and outcome contract, not a host behavior test."""

from conftest import ROOT


def test_hooks_requires_evidence_before_recommending_a_hook_or_no_hook():
    topic = ROOT / "skills/discovery/hooks-discovery/SKILL.md"
    instructions = " ".join(topic.read_text(encoding="utf-8").split())

    assert "Verify the native event and payload" not in instructions
    assert "Name the host version, event, and payload fields" in instructions
    assert "Cite the host contract and authorized read-only evidence for the target scope" in instructions
    assert "Mark target behavior as unknown when the evidence does not establish it" in instructions
    assert "Do not configure or fire a hook during discovery" in instructions
    assert "what happens when delivery repeats or the hook fails" in instructions
    assert "explain why the existing check or manual path meets the need" in instructions
    assert "A recommendation to use no hook is not a scope exclusion or a deferral" in instructions
    assert "If missing evidence could change the choice, return a blocker" in instructions
