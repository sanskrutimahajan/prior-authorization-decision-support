"""Check that relative links in tracked Markdown files point to files that exist.

Usage: python .github/scripts/check_md_links.py   (run from anywhere inside the repo)

Checks inline links and images ``[text](target)`` and reference definitions
``[id]: target``. Skips external links (any URL scheme such as https: or mailto:),
same-page anchors (``#section``) and anything inside code fences or inline code.
Anchors after a file path are ignored; only the file is checked. A target starting
with ``/`` is resolved from the repository root, as GitHub does.
Exits 1 and lists every broken link if any are found. Standard library only.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

INLINE = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+[\"'(].*?)?\s*\)")
REFERENCE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*(<[^>]*>|\S+)")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+)(?:(?!\1).)+?\1")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def repo_root() -> Path:
    out = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True
    )
    return Path(out.stdout.strip())


def markdown_files(root: Path) -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.md"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return [root / name for name in out.stdout.split("\0") if name]


def targets(text: str) -> list[tuple[int, str]]:
    """Return (line number, link target) for every link outside code."""
    found: list[tuple[int, str]] = []
    fence: str | None = None
    for number, line in enumerate(text.splitlines(), start=1):
        match = FENCE.match(line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker[0] * len(marker)
            elif marker.startswith(fence):
                fence = None
            continue
        if fence is not None:
            continue
        line = INLINE_CODE.sub("", line)
        for m in INLINE.finditer(line):
            found.append((number, m.group(1)))
        ref = REFERENCE.match(line)
        if ref:
            found.append((number, ref.group(1)))
    return found


def broken_link(root: Path, source: Path, target: str) -> bool:
    target = target.strip("<>")
    if not target or target.startswith("#") or SCHEME.match(target):
        return False
    path = unquote(target.split("#", 1)[0].split("?", 1)[0])
    if not path:
        return False
    base = root if path.startswith("/") else source.parent
    return not (base / path.lstrip("/")).exists()


def main() -> int:
    root = repo_root()
    files = markdown_files(root)
    problems: list[str] = []
    checked = 0
    for source in files:
        for number, target in targets(source.read_text(encoding="utf-8")):
            checked += 1
            if broken_link(root, source, target):
                problems.append(f"{source.relative_to(root)}:{number}: broken link -> {target}")
    for problem in problems:
        print(problem)
    print(
        f"{len(files)} Markdown files, {checked} links checked, {len(problems)} broken.",
        file=sys.stderr,
    )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
