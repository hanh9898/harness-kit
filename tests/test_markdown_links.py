"""Repository-wide Markdown link and anchor validation."""

import subprocess
from pathlib import Path

from conftest import ROOT
from tools.check_markdown_links import (
    check_links,
    heading_anchors,
    links_in,
    main,
    markdown_files,
    markdown_prose,
)


def stage_fixture(tmp_path, files):
    root = tmp_path / "repo"
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    subprocess.run(["git", "init", "--quiet", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "--all"], check=True)
    return root


def test_repository_markdown_links_are_valid():
    assert check_links(ROOT) == []
    assert check_links(Path(".")) == []


def test_markdown_files_uses_staged_paths_and_excludes_untracked(tmp_path):
    root = stage_fixture(
        tmp_path,
        {
            "source.md": "[tracked](target.md)\n",
            "target.md": "# Target\n",
            'quoted "café".md': "# Non-ASCII filename\n",
        },
    )
    (root / "untracked.md").write_text("# Untracked\n", encoding="utf-8")
    assert markdown_files(root) == [
        root / 'quoted "café".md',
        root / "source.md",
        root / "target.md",
    ]


def test_link_checker_ignores_code_comments_and_external_urls():
    text = """[good](README.md)

```md
[missing](missing.md#nope)
```

`[missing](missing.md)`

<!-- [missing](missing.md) -->
[external](https://example.com/missing.md)
    """
    assert list(links_in(text)) == [("README.md", 1), ("https://example.com/missing.md", 10)]
    assert "[missing](missing.md" in markdown_prose(text)


def test_link_checker_supports_images_balanced_destinations_and_references():
    text = """[full][guide] [shortcut] ![image](assets/icon(v2).svg)

[guide]: docs/guide.md#start
[shortcut]: docs/guide.md#start
"""
    links = list(links_in(text))
    assert links.count(("assets/icon(v2).svg", 1)) == 1
    assert links.count(("docs/guide.md#start", 1)) == 2


def test_link_checker_rejects_malformed_destinations_and_unescapes_punctuation(tmp_path):
    assert list(links_in('[bad](target.md "title"')) == []
    root = stage_fixture(
        tmp_path,
        {
            "source.md": r"[escaped](escaped\(name\).md)\n",
            "escaped(name).md": "# Escaped destination\n",
        },
    )
    assert list(links_in(r"[escaped](escaped\(name\).md)")) == [("escaped(name).md", 1)]
    assert check_links(root) == []


def test_heading_anchors_use_visible_text_and_ignore_fake_headings():
    text = """# [Visible `code`](raw(target).md)

```md
# Fake fenced heading
```

<!-- # Fake comment heading -->

Setext `heading`
----------------
"""
    assert heading_anchors(text) == {"visible-code", "setext-heading"}


def test_heading_anchors_preserve_literal_link_syntax_in_inline_code():
    assert heading_anchors("# `literal [text](target.md)`\n") == {"literal-texttargetmd"}


def test_link_checker_supports_directory_readme_and_skips_non_markdown_fragments(tmp_path):
    root = stage_fixture(
        tmp_path,
        {
            "source.md": "[directory](docs/#directory-anchor) [asset](asset.txt#not-checked)\n",
            "docs/README.md": "# Directory Anchor\n",
            "asset.txt": "plain text\n",
        },
    )
    assert check_links(root) == []


def test_link_checker_reports_missing_targets_and_anchors(tmp_path, capsys):
    root = stage_fixture(
        tmp_path,
        {"source.md": "[missing](missing.md) [stale](target.md#absent)\n", "target.md": "# Present\n"},
    )
    issues = check_links(root)
    assert [(issue.target, issue.reason) for issue in issues] == [
        ("missing.md", "target does not exist"),
        ("target.md#absent", "anchor does not exist"),
    ]
    assert main([str(root)]) == 1
    output = capsys.readouterr()
    assert "2 broken Markdown link(s)" in output.err
    assert "target does not exist" in output.out


def test_heading_anchors_disambiguate_duplicate_headings():
    assert heading_anchors("# Same\n# Same\n") == {"same", "same-1"}
