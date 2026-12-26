"""Section-aware chunking of the stored policy texts (PLAN.md Phase 2, Task 2).

A stored text is split on its `## ` headings, then inside each section:
- each top-level numbered item (`1.`, `4a.`) is one chunk, together with what belongs to it: its
  indented sub-items, `AND`/`OR` connector lines, and a list that restarts at a lower number
  (CMS L39240 Limitations item 13 is followed by its own unindented list 1-4; that list stays
  with item 13 until the numbering picks up again at 14);
- text before the first numbered item (for example "covered when 1, 2 and 3 are met, and at least
  one of 4a or 4b") and unindented text after an item are chunks of their own;
- a section without a numbered list is grouped by line (one paragraph per line in these texts)
  into chunks of at most `MAX_CHARS` characters; a single longer line stays whole.

The header (title, fictional marker, policy number, version and dates, before the first heading)
is not chunked: its facts come from `policies/manifest.json` into each chunk's fields.

Each chunk's text is exactly `source[start:end]`, so a quote found in a chunk is a quote from the
stored policy. `embed_text` is the text to embed: the section path joined with `PATH_SEPARATOR`
(" \u203a ", a right-pointing angle quotation mark), then ": ", then the text.

A chunk's id comes from its place in the document, not from a counter, so it stays the same when
another section changes: `<doc_id>:<heading slug>:<item label>` for a numbered item (for example
`demo-payer-c_lesi_v1:indications:4a`), `:intro` for text before the first item, `:notes` for text
after an item (`:notes-2`, ... when a section has more than one), and `<doc_id>:<heading slug>` for
an unnumbered section, with `-p1`, `-p2`, ... when it is split.

The stored texts are plain text without pages, so `page` is None; the field is there for the PDF
documents of Phase 3.

    uv run python -m app.policy_rag.chunking
"""

from __future__ import annotations

import argparse
import re
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.policy_rag.corpus import POLICIES, load_json

MAX_CHARS = 1500
PATH_SEPARATOR = " \u203a "
_CONNECTORS = {"AND", "OR"}
_NUMBERED = re.compile(r"(\d+)([a-z]?)\. ")


class Chunk(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    chunk_id: str
    doc_id: str
    source: str
    scenario: str
    title: str
    payer: str | None
    policy_number: str | None
    version: str | None
    effective_date: date
    superseded_by_version: str | None
    superseded_on: date | None
    section_path: tuple[str, ...]
    embed_text: str
    page: int | None
    start: int
    end: int
    text: str


class _Line:
    __slots__ = ("end", "start", "text")

    def __init__(self, text: str, start: int, end: int) -> None:
        self.text = text
        self.start = start
        self.end = end


def _lines(text: str) -> list[_Line]:
    out: list[_Line] = []
    pos = 0
    for raw in text.splitlines(keepends=True):
        body = raw.rstrip("\r\n")
        out.append(_Line(body, pos, pos + len(body)))
        pos += len(raw)
    return out


def _sections(text: str) -> list[tuple[str, list[_Line]]]:
    """(heading, body lines) for every `## ` section; the header before the first is dropped."""
    found: list[tuple[str, list[_Line]]] = []
    for line in _lines(text):
        if line.text.startswith("## "):
            found.append((line.text[3:].strip(), []))
        elif found:
            found[-1][1].append(line)
    return found


def _item_number(line: str) -> tuple[int, str] | None:
    match = _NUMBERED.match(line)
    return (int(match.group(1)), match.group(2)) if match else None


def _split_section(body: list[_Line]) -> list[tuple[str | None, list[_Line]]]:
    """(item label or None, lines) groups of one section, in order."""
    lines = [ln for ln in body if ln.text.strip()]
    if not any(_item_number(ln.text) for ln in lines):
        groups: list[tuple[str | None, list[_Line]]] = []
        current: list[_Line] = []
        for ln in lines:
            if current and ln.end - current[0].start > MAX_CHARS:
                groups.append((None, current))
                current = []
            current.append(ln)
        if current:
            groups.append((None, current))
        return groups

    groups = []
    label: str | None = None
    top = 0
    current = []
    for ln in lines:
        number = _item_number(ln.text)
        if number is not None and number[0] >= top:
            if current:
                groups.append((label, current))
            label, top, current = f"{number[0]}{number[1]}", number[0], [ln]
        elif label is not None and (
            number is not None or ln.text[0].isspace() or ln.text.strip() in _CONNECTORS
        ):
            current.append(ln)  # sub-item, restarted sub-list or connector of the current item
        elif label is None and current:
            current.append(ln)  # more text before the first item
        else:
            if current:
                groups.append((label, current))
            label, current = None, [ln]
    if current:
        groups.append((label, current))
    return groups


def slugify(value: str) -> str:
    """Lower case, runs of anything but letters and digits as one "-"."""
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def _id_parts(groups: list[tuple[str | None, list[_Line]]]) -> list[str]:
    """The id suffix of each group of one section (see the module docstring)."""
    if all(label is None for label, _ in groups):
        return [""] if len(groups) == 1 else [f"-p{i}" for i in range(1, len(groups) + 1)]
    parts: list[str] = []
    seen_item = False
    notes = 0
    for label, _ in groups:
        if label is not None:
            seen_item = True
            parts.append(f":{slugify(label)}")
        elif not seen_item:
            parts.append(":intro")
        else:
            notes += 1
            parts.append(":notes" if notes == 1 else f":notes-{notes}")
    return parts


def _optional_date(value: Any) -> date | None:
    return date.fromisoformat(value) if isinstance(value, str) else None


def chunk_document(doc: dict[str, Any], text: str) -> list[Chunk]:
    """The chunks of one stored policy text, with its manifest entry `doc` as metadata."""
    superseded = doc.get("superseded_by") or {}
    chunks: list[Chunk] = []
    for heading, body in _sections(text):
        groups = _split_section(body)
        for (label, group), id_part in zip(groups, _id_parts(groups), strict=True):
            start, end = group[0].start, group[-1].end
            path = (doc["title"], heading) + ((label,) if label else ())
            chunk_id = f"{doc['doc_id']}:{slugify(heading)}{id_part}"
            if any(c.chunk_id == chunk_id for c in chunks):
                raise ValueError(f"duplicate chunk id {chunk_id}")
            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    doc_id=doc["doc_id"],
                    source=doc["source"],
                    scenario=doc["scenario"],
                    title=doc["title"],
                    payer=doc.get("payer"),
                    policy_number=doc.get("policy_number"),
                    version=doc.get("version"),
                    effective_date=date.fromisoformat(doc["effective_date"]),
                    superseded_by_version=superseded.get("version"),
                    superseded_on=_optional_date(superseded.get("effective_date")),
                    section_path=path,
                    embed_text=PATH_SEPARATOR.join(path) + ": " + text[start:end],
                    page=None,
                    start=start,
                    end=end,
                    text=text[start:end],
                )
            )
    return chunks


def chunk_corpus(root: Path = POLICIES) -> list[Chunk]:
    """The chunks of every document listed in `root/manifest.json`, in manifest order."""
    chunks: list[Chunk] = []
    for doc in load_json(root / "manifest.json")["documents"]:
        text = (root / doc["path"]).read_text(encoding="utf-8")
        chunks.extend(chunk_document(doc, text))
    return chunks


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Print chunk counts and sizes per policy.")
    parser.add_argument("--root", type=Path, default=POLICIES)
    args = parser.parse_args(argv)
    chunks = chunk_corpus(args.root)
    by_doc: dict[str, list[int]] = {}
    for c in chunks:
        by_doc.setdefault(c.doc_id, []).append(len(c.text))
    print(f"{'doc_id':<28} {'chunks':>6} {'min':>5} {'max':>5}")
    for doc_id, sizes in by_doc.items():
        print(f"{doc_id:<28} {len(sizes):>6} {min(sizes):>5} {max(sizes):>5}")
    print(f"{'total':<28} {len(chunks):>6}")


if __name__ == "__main__":
    main()
