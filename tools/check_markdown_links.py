"""Validate tracked Markdown links and anchors in the repository.

Git's index determines which Markdown paths to scan, while file contents come
from the working tree. Fragments are checked for Markdown targets and a
directory's ``README.md`` when present; fragments on other file types are
outside this checker's scope.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt


MARKDOWN = MarkdownIt("commonmark")
HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
HTML_ANCHOR = re.compile(r'<a\s+(?:id|name)=["\']([^"\']+)["\']\s*>', re.I)


@dataclass(frozen=True)
class LinkIssue:
    source: Path
    line: int
    target: str
    reason: str

    def __str__(self) -> str:
        return f"{self.source}:{self.line}: {self.target!r}: {self.reason}"


def _line(token) -> int:
    return token.map[0] + 1 if token.map else 1


def links_in(text: str):
    """Yield destinations with the containing block's line, not exact link positions."""
    for token in MARKDOWN.parse(text):
        if token.type != "inline":
            continue
        for child in token.children or ():
            if child.type == "link_open":
                yield child.attrGet("href") or "", _line(token)
            elif child.type == "image":
                yield child.attrGet("src") or "", _line(token)


def _inline_text(token) -> str:
    pieces: list[str] = []
    for child in token.children or ():
        if child.type in {"text", "code_inline"}:
            pieces.append(child.content)
        elif child.type in {"softbreak", "hardbreak"}:
            pieces.append(" ")
        elif child.type == "image":
            pieces.append(child.content)
    return "".join(pieces)


def _github_slug(text: str) -> str:
    return re.sub(r"[^\w -]", "", text.lower()).replace(" ", "-")


def _html_anchors(text: str) -> set[str]:
    return set(HTML_ANCHOR.findall(HTML_COMMENT.sub("", text)))


def heading_anchors(text: str) -> set[str]:
    anchors: set[str] = set()
    tokens = MARKDOWN.parse(text)
    for index, token in enumerate(tokens):
        if token.type == "heading_open" and index + 1 < len(tokens):
            slug = _github_slug(_inline_text(tokens[index + 1]))
            candidate = slug
            suffix = 0
            while candidate in anchors:
                suffix += 1
                candidate = f"{slug}-{suffix}"
            anchors.add(candidate)
        elif token.type == "html_block":
            anchors.update(_html_anchors(token.content))
        elif token.type == "inline":
            for child in token.children or ():
                if child.type == "html_inline":
                    anchors.update(_html_anchors(child.content))
    return anchors


def markdown_files(root: Path) -> list[Path]:
    root = root.resolve()
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--", "*.md", "*.markdown"],
        check=True,
        capture_output=True,
    )
    return [root / os.fsdecode(relative) for relative in result.stdout.split(b"\0") if relative]


def check_links(root: Path) -> list[LinkIssue]:
    root = root.resolve()
    issues: list[LinkIssue] = []
    anchor_cache: dict[Path, set[str]] = {}
    for source in markdown_files(root):
        source_relative = source.relative_to(root)
        try:
            text = source.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            issues.append(LinkIssue(source_relative, 1, str(source_relative), f"tracked source cannot be read: {exc}"))
            continue
        for target, line in links_in(text):
            if not target.strip():
                issues.append(LinkIssue(source_relative, line, target, "empty link destination"))
                continue
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc:
                continue
            path = unquote(parsed.path)
            if path.startswith("/"):
                destination = (root / path.lstrip("/")).resolve()
            else:
                destination = (source.parent / path).resolve() if path else source.resolve()
            try:
                destination.relative_to(root)
            except ValueError:
                issues.append(LinkIssue(source_relative, line, target, "resolves outside repository"))
                continue
            if not destination.exists():
                issues.append(LinkIssue(source_relative, line, target, "target does not exist"))
                continue
            if parsed.fragment:
                anchor_target = destination
                if destination.is_dir():
                    readme = destination / "README.md"
                    if not readme.is_file():
                        continue
                    anchor_target = readme
                elif destination.suffix.casefold() not in {".md", ".markdown"}:
                    continue
                if anchor_target not in anchor_cache:
                    anchor_cache[anchor_target] = heading_anchors(anchor_target.read_text(encoding="utf-8"))
                if unquote(parsed.fragment) not in anchor_cache[anchor_target]:
                    issues.append(LinkIssue(source_relative, line, target, "anchor does not exist"))
    return issues


def main(argv: list[str] | None = None) -> int:
    root = Path(argv[0]).resolve() if argv else Path(__file__).resolve().parents[1]
    issues = check_links(root)
    if issues:
        for issue in issues:
            print(issue)
        print(f"{len(issues)} broken Markdown link(s)", file=sys.stderr)
        return 1
    print(f"Checked {len(markdown_files(root))} Markdown files: no broken internal links")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
