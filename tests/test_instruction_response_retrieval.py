"""Public catalog and relocated-reference checks; not runtime acceptance."""
import re
import shutil

from conftest import KIT_CLI, ROOT, run


def test_instruction_design_is_retrievable_with_its_source_scope():
    result = run(KIT_CLI, "show", "instruction-and-response-design")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "certainty: inferred" in result.stdout
    assert "instruction-response/DESIGN.md" in result.stdout
    assert "issues/15" in result.stdout


def test_people_facing_entries_and_authoring_routes_share_the_output_rule():
    link = "instruction-response/WRITING.md#words-people-see"
    sources = [
        "kit/PROPOSAL-ENTRY.md",
        "kit/BOT-TEMPLATE.md",
        "skills/harness/harness-evolve/CHANGE-FLOW.md",
        "skills/harness/harness-implement/WORK.md",
        "skills/harness/harness-implement/EXECUTION.md",
    ]
    sources += [f"skills/harness/harness-{name}/SKILL.md"
                for name in ("setup", "evolve", "implement", "library")]
    for source in sources:
        assert any(target.endswith(link) for target in re.findall(
            r"\]\(([^)]+)\)", (ROOT / source).read_text(encoding="utf-8")
        )), source


def test_instruction_references_survive_plugin_relocation(tmp_path):
    plugin = tmp_path / "relocated plugin"
    for folder in ("skills", "kit"):
        shutil.copytree(ROOT / folder, plugin / folder)
    reference = plugin / "kit/instruction-response"
    assert reference.is_dir()
    for source in reference.glob("*.md"):
        for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", source.read_text()):
            if "://" not in target:
                assert (source.parent / target).is_file(), (source.name, target)


def test_bot_and_skill_authoring_use_the_same_standalone_preparation():
    for source in (
        "kit/BOT-TEMPLATE.md",
        "skills/harness/harness-evolve/CHANGE-FLOW.md",
        "skills/harness/harness-implement/EXECUTION.md",
    ):
        assert "instruction-response/WRITING.md#prepare-standalone-instructions" in (
            ROOT / source
        ).read_text(encoding="utf-8"), source
