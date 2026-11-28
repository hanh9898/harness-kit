"""Validate tracked Markdown links and anchors in the repository.

Only Markdown paths in Git's index are scanned, so staged additions are included
and unrelated untracked files are not. Fragments are checked for Markdown files
and for a directory's ``README.md`` when present; fragments on other file types
are skipped because their anchors are outside this checker's scope.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit


FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
INLINE_CODE = re.compile(r"(?<!`)`+[^`\n]+?`+(?!`)")
INLINE_LINK_START = re.compile(r"!?\[[^\]\n]+\]\(")
REFERENCE_DEFINITION = re.compile(r"^ {0,3}\[([^]\n]+)\]:\s*(<[^>\n]+>|\S+)", re.M)
REFERENCE_LINK = re.compile(r"!?\[([^]\n]+)\]\[([^]\n]*)\]")
REFERENCE_SHORTCUT = re.compile(r"(?<![!])\[([^]\n]+)\](?!\s*(?:\(|\[|:))")
HTML_ANCHOR = re.compile(r'<a\s+(?:id|name)=["\']([^"\']+)["\']\s*>', re.I)
ESCAPABLE_PUNCTUATION = {
    character
    for start, end in ((33, 47), (58, 64), (91, 96), (123, 126))
    for character in (chr(code) for code in range(start, end + 1))
}


@dataclass(frozen=True)
class LinkIssue:
    source: Path
    line: int
    target: str
    reason: str

    def __str__(self) -> str:
        return f"{self.source}:{self.line}: {self.target!r}: {self.reason}"


def markdown_prose(text: str) -> str:
    """Return Markdown outside fenced code and HTML comments.

    Inline code is retained so its visible text contributes to heading slugs;
    link extraction masks it separately.
    """
    lines: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        marker = FENCE.fullmatch(line)
        if fence is None:
            if marker:
                fence = marker[1]
                lines.append("")
            else:
                lines.append(line)
        elif marker and marker[1].startswith(fence) and not marker[2].strip():
            fence = None
            lines.append("")
        else:
            lines.append("")
    return HTML_COMMENT.sub(lambda match: "\n" * match.group().count("\n"), "\n".join(lines))


def _without_inline_code(text: str) -> str:
    return INLINE_CODE.sub(lambda match: " " * len(match.group()), text)


def _unescape_destination(target: str) -> str:
    result: list[str] = []
    cursor = 0
    while cursor < len(target):
        if target[cursor] == "\\" and cursor + 1 < len(target) and target[cursor + 1] in ESCAPABLE_PUNCTUATION:
            result.append(target[cursor + 1])
            cursor += 2
        else:
            result.append(target[cursor])
            cursor += 1
    return "".join(result)


def _parse_inline_target(text: str, start: int) -> tuple[str, int] | None:
    """Parse a destination after ``[label](``, including balanced parentheses."""
    if start >= len(text):
        return None
    if text[start] == "<":
        end = text.find(">", start + 1)
        if end < 0:
            return None
        target, cursor = _unescape_destination(text[start + 1:end]), end + 1
        close = text.find(")", cursor)
        return (target, close + 1) if close >= 0 else None

    cursor, depth = start, 0
    while cursor < len(text):
        char = text[cursor]
        if char == "\\" and cursor + 1 < len(text):
            cursor += 2
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            if depth == 0:
                return _unescape_destination(text[start:cursor]), cursor + 1
            depth -= 1
        elif char.isspace() and depth == 0:
            close = text.find(")", cursor)
            if close < 0:
                return None
            return _unescape_destination(text[start:cursor]), close + 1
        cursor += 1
    return None


def _inline_links(text: str):
    prose = _without_inline_code(markdown_prose(text))
    for match in INLINE_LINK_START.finditer(prose):
        parsed = _parse_inline_target(prose, match.end())
        if parsed is not None:
            target, end = parsed
            yield target, prose.count("\n", 0, match.start()) + 1, match.start(), end


def _heading_text(text: str) -> str:
    """Keep visible Markdown heading text while dropping link destinations."""
    code_spans: list[str] = []

    def protect_code(match: re.Match[str]) -> str:
        code_spans.append(match.group()[1:-1])
        return f"\x00{len(code_spans) - 1}\x00"

    text = INLINE_CODE.sub(protect_code, text)
    result: list[str] = []
    cursor = 0
    for match in INLINE_LINK_START.finditer(text):
        parsed = _parse_inline_target(text, match.end())
        if parsed is None:
            continue
        _, end = parsed
        label_start = match.start() + (1 if text[match.start()] == "!" else 0) + 1
        label_end = text.find("]", label_start)
        result.append(text[cursor:label_start])
        result.append(text[label_start:label_end])
        cursor = end
    result.append(text[cursor:])
    visible = "".join(result)
    visible = re.sub(r"!?\[([^]\n]+)\]\[[^]\n]*\]", r"\1", visible)
    visible = re.sub(r"<[^>]+>", "", visible)
    visible = visible.replace("`", "")
    for index, code in enumerate(code_spans):
        visible = visible.replace(f"\x00{index}\x00", code)
    return visible


def heading_anchors(text: str) -> set[str]:
    prose = markdown_prose(text)
    anchors: set[str] = set()
    lines = prose.splitlines()
    headings: list[str] = []
    for index, line in enumerate(lines):
        match = re.match(r"^ {0,3}#{1,6} +(.+?) *#* *$", line)
        if match:
            headings.append(match.group(1))
        elif index and line.strip() and re.fullmatch(r" {0,3}(?:=+|-+)\s*", line):
            previous = lines[index - 1]
            if previous.strip():
                headings.append(previous.strip())
    for heading in headings:
        slug = re.sub(r"[^\w -]", "", _heading_text(heading).casefold()).replace(" ", "-")
        candidate = slug
        suffix = 0
        while candidate in anchors:
            suffix += 1
            candidate = f"{slug}-{suffix}"
        anchors.add(candidate)
    anchors.update(HTML_ANCHOR.findall(prose))
    return anchors


def links_in(text: str):
    prose = _without_inline_code(markdown_prose(text))
    definitions = {
        " ".join(label.casefold().split()): target.strip("<>")
        for label, target in REFERENCE_DEFINITION.findall(prose)
    }
    for target, line, _, _ in _inline_links(text):
        yield target, line
    for match in REFERENCE_LINK.finditer(prose):
        label, reference = match.groups()
        target = definitions.get(" ".join((reference or label).casefold().split()))
        if target is not None:
            yield target, prose.count("\n", 0, match.start()) + 1
    for match in REFERENCE_SHORTCUT.finditer(prose):
        target = definitions.get(" ".join(match.group(1).casefold().split()))
        if target is not None:
            yield target, prose.count("\n", 0, match.start()) + 1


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
        for target, line in links_in(source.read_text(encoding="utf-8")):
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc:
                continue
            destination = (source.parent / unquote(parsed.path)).resolve() if parsed.path else source.resolve()
            try:
                destination.relative_to(root)
            except ValueError:
                issues.append(LinkIssue(source.relative_to(root), line, target, "resolves outside repository"))
                continue
            if not destination.exists():
                issues.append(LinkIssue(source.relative_to(root), line, target, "target does not exist"))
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
                    issues.append(LinkIssue(source.relative_to(root), line, target, "anchor does not exist"))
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
