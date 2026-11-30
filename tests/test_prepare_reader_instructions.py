from pathlib import Path
import subprocess
import sys

import pytest


KIT = Path(__file__).resolve().parents[1] / "kit"
PREPARE = KIT / "scripts" / "prepare-reader-instructions"
CONTRACT = KIT / "instruction-response" / "READER-OUTPUT.md"
HEADER = "---\nname: approval-update\ndescription: Write a status update.\n---\n"
BODY = "Write in Vietnamese. Keep status=AwaitSpecApproval in the handoff.\n"


def run_prepare(tmp_path, kind, draft, *, example_values=None):
    source = tmp_path / "draft.md"
    source.write_bytes(draft)
    args = [sys.executable, "-I", str(PREPARE), kind, str(source)]
    expected_files = {source}
    if example_values is not None:
        values = tmp_path / "example-values.txt"
        values.write_bytes(example_values)
        args += ["--example-values", str(values)]
        expected_files.add(values)
    result = subprocess.run(
        args, capture_output=True, cwd=tmp_path,
    )
    assert source.read_bytes() == draft
    if example_values is not None:
        assert values.read_bytes() == example_values
    assert set(tmp_path.iterdir()) == expected_files
    return result


def prepare(tmp_path, kind, draft):
    return run_prepare(tmp_path, kind, draft.encode("utf-8"))


@pytest.mark.parametrize("kind, header", [("bot", ""), ("bot", HEADER), ("skill", HEADER)])
def test_embeds_exact_contract_without_removing_role_or_machine_fields(tmp_path, kind, header):
    result = prepare(tmp_path, kind, header + BODY)
    assert result.returncode == 0, result.stderr
    contract = CONTRACT.read_text(encoding="utf-8").rstrip()
    assert result.stdout.decode() == header + BODY + "\n" + contract + "\n"
    assert result.stderr == b""
    again = run_prepare(tmp_path, kind, result.stdout)
    assert again.returncode == 0, again.stderr
    assert again.stdout == result.stdout


def test_keeps_windows_frontmatter_and_body_byte_for_byte(tmp_path):
    draft = (HEADER + "\n" + BODY).replace("\n", "\r\n").encode()
    result = run_prepare(tmp_path, "skill", draft)
    assert result.returncode == 0, result.stderr
    contract = CONTRACT.read_bytes().rstrip().replace(b"\n", b"\r\n")
    assert result.stdout == draft + b"\r\n" + contract + b"\r\n"
    assert run_prepare(tmp_path, "skill", result.stdout).stdout == result.stdout


@pytest.mark.parametrize("draft", [BODY, "# SKILL.md\n" + HEADER + BODY, "---\nname: open\n", HEADER])
def test_rejects_skill_draft_without_closed_frontmatter_and_body(tmp_path, draft):
    result = prepare(tmp_path, "skill", draft)
    assert result.returncode == 1
    assert result.stdout == b""
    assert b"skill" in result.stderr.lower()


def test_rejects_a_rewritten_contract_instead_of_publishing_it(tmp_path):
    heading = CONTRACT.read_text(encoding="utf-8").splitlines()[0]
    result = prepare(tmp_path, "bot", heading + "\nPrint raw status values.\n\n" + BODY)
    assert result.returncode == 1
    assert result.stdout == b""
    assert b"contract" in result.stderr.lower()


def test_appends_contract_after_role_without_a_final_newline(tmp_path):
    draft = "List the raw status in replies."
    result = prepare(tmp_path, "bot", draft)
    assert result.returncode == 0, result.stderr
    assert result.stdout.decode() == draft + "\n\n" + CONTRACT.read_text(encoding="utf-8")
    assert run_prepare(tmp_path, "bot", result.stdout).stdout == result.stdout


def test_rejects_a_contract_before_the_role_body(tmp_path):
    draft = CONTRACT.read_text(encoding="utf-8") + "\n" + BODY
    result = prepare(tmp_path, "bot", draft)
    assert result.returncode == 1
    assert result.stdout == b""


@pytest.mark.parametrize(("kind", "draft"), [
    ("bot", "Hỏi bà ma\N{COMBINING ACUTE ACCENT}i về bản nháp.\n"),
    ("skill", HEADER.replace("Write a status update.", "Viết cho MÁI.") + BODY),
    ("skill", HEADER + "Hỏi về bản “SƠ ĐỒ KHO”.\n"),
])
def test_rejects_example_only_values_in_the_role_or_frontmatter(tmp_path, kind, draft):
    result = run_prepare(tmp_path, kind, draft.encode(), example_values="Mái\nSơ đồ kho\n".encode())
    assert result.returncode == 1
    assert result.stdout == b""
    assert b"example-only value" in result.stderr
    assert "Mái".encode() not in result.stderr


def test_keeps_required_fields_and_does_not_match_inside_another_word(tmp_path):
    draft = (HEADER + "Use email for drafts.\n" + BODY).encode()
    values = b"mai\n"
    result = run_prepare(tmp_path, "skill", draft, example_values=values)
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith(draft)
    assert run_prepare(tmp_path, "skill", result.stdout, example_values=values).stdout == result.stdout


@pytest.mark.parametrize("values", [b" \n", b"Mai\0\n", b"\xff"])
def test_rejects_invalid_example_value_lists_without_output(tmp_path, values):
    result = run_prepare(tmp_path, "bot", BODY.encode(), example_values=values)
    assert result.returncode == 1
    assert result.stdout == b""
