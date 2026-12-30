"""Paged synthetic documents: exact page text and evidence offsets, rendered to PDF.

Ported from the archived ai-layer (`priorauth_datagen/paged.py`, tag `archive/ai-layer-snapshot`)
for PLAN.md Phase 3 Task 1; the layout and rendering code is unchanged.

A document is built as logical lines, some carrying evidence anchors. Layout wraps lines to the
page width (a wrap turns a space into a newline, so offsets inside a line never shift), keeps each
logical line on one page, and adds per-page headers and footers. The resulting page text is the
source of truth for the answer key; the PDF draws exactly that text. Scanned documents are the same
pages rasterized with fax-like artifacts, made bilevel, and saved without a text layer.
"""

from __future__ import annotations

import io
import math
import random
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

ROW_SEP = "   "  # table cells in the page text are joined by three spaces


@dataclass(frozen=True)
class Ev:
    """A piece of text whose position is recorded."""

    text: str


@dataclass(frozen=True)
class Anchor:
    line: int  # logical line index; -1 - k for header line k (repeated on every page)
    start: int
    end: int


@dataclass(frozen=True)
class Line:
    text: str
    style: str  # title | heading | body | row | small
    cells: tuple[str, ...] = ()


def _join(parts: Sequence[str | Ev], line_index: int) -> tuple[str, list[Anchor]]:
    text, anchors = "", []
    for p in parts:
        if isinstance(p, Ev):
            anchors.append(Anchor(line_index, len(text), len(text) + len(p.text)))
            text += p.text
        else:
            text += p
    return text, anchors


class PagedDoc:
    def __init__(self, doc_id: str, doc_type: str) -> None:
        self.doc_id = doc_id
        self.doc_type = doc_type
        self.lines: list[Line] = []
        self.header: list[str] = []
        self.footer_style = "Page {i} of {n}"
        self.geometry = "helvetica"  # key in GEOMETRIES
        self.anchors: list[Anchor] = []

    def set_header(self, *lines: Sequence[str | Ev]) -> list[list[Anchor]]:
        out = []
        for k, parts in enumerate(lines):
            text, anchors = _join(parts, -1 - k)
            self.header.append(text)
            self.anchors += anchors
            out.append(anchors)
        return out

    def add(self, *parts: str | Ev, style: str = "body") -> list[Anchor]:
        text, anchors = _join(parts, len(self.lines))
        self.lines.append(Line(text, style))
        self.anchors += anchors
        return anchors

    def row(self, *cells: str | Ev) -> list[Anchor]:
        parts: list[str | Ev] = []
        for i, c in enumerate(cells):
            if i:
                parts.append(ROW_SEP)
            parts.append(c)
        text, anchors = _join(parts, len(self.lines))
        plain = tuple(c.text if isinstance(c, Ev) else c for c in cells)
        self.lines.append(Line(text, "row", plain))
        self.anchors += anchors
        return anchors

    def blank(self) -> None:
        self.lines.append(Line("", "body"))


@dataclass(frozen=True)
class Geometry:
    font: str = "Helvetica"
    bold: str = "Helvetica-Bold"
    size: float = 10.5
    leading: float = 14.0
    margin: float = 54.0

    @property
    def width(self) -> float:
        return float(letter[0]) - 2 * self.margin


GEOMETRIES = {
    "helvetica": Geometry(),
    "times": Geometry("Times-Roman", "Times-Bold", 11.5, 15.0, 60.0),
    "courier": Geometry("Courier", "Courier-Bold", 10.0, 13.0, 50.0),
    "large": Geometry("Helvetica", "Helvetica-Bold", 12.0, 17.0, 64.0),
}


@dataclass
class PhysLine:
    text: str
    style: str
    cells: tuple[str, ...] = ()


@dataclass
class LaidOut:
    doc_id: str
    doc_type: str
    geometry: Geometry
    pages: list[list[PhysLine]]
    page_texts: list[str]
    line_pos: dict[int, list[tuple[int, int]]] = field(default_factory=dict)  # line -> (page, off)

    def locate(self, anchor: Anchor) -> list[tuple[int, int, int]]:
        """(page, start, end) for an anchor; header anchors appear once per page."""
        return [(p, off + anchor.start, off + anchor.end) for p, off in self.line_pos[anchor.line]]


def _font_for(style: str, g: Geometry) -> tuple[str, float]:
    if style == "title":
        return g.bold, g.size + 2.5
    if style == "heading":
        return g.bold, g.size
    if style == "small":
        return g.font, g.size - 1.5
    return g.font, g.size


def _wrap(text: str, font: str, size: float, width: float) -> list[str]:
    """Greedy wrap at spaces; returns physical lines whose '\\n'.join equals text with breaks."""
    if stringWidth(text, font, size) <= width or " " not in text:
        return [text]
    lines, current = [], ""
    for word in text.split(" "):
        candidate = word if not current else current + " " + word
        if current and stringWidth(candidate, font, size) > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    lines.append(current)
    return lines


def _row_fits(ln: Line, g: Geometry) -> bool:
    col = g.width / len(ln.cells)
    return all(stringWidth(c, g.font, g.size) <= col - 8 for c in ln.cells)


def layout(doc: PagedDoc, g: Geometry, fax_line: str | None = None) -> LaidOut:
    """Wrap and paginate. `fax_line` may contain {i} and {n} (page number, page count)."""
    for text in [*doc.header, *(ln.text for ln in doc.lines)]:
        text.encode("latin-1")  # standard PDF fonts: fail loudly on characters they cannot draw
    n_header = len(doc.header) + (1 if fax_line else 0)
    capacity = math.floor((float(letter[1]) - 2 * g.margin) / g.leading) - n_header - 2
    pages_idx: list[list[tuple[int, list[str]]]] = [[]]
    used = 0
    lines_in = [
        Line(ln.text, "body") if ln.style == "row" and not _row_fits(ln, g) else ln
        for ln in doc.lines  # a row too wide for its columns is drawn as wrapped text
    ]
    for i, ln in enumerate(lines_in):
        font, size = _font_for(ln.style, g)
        phys = [ln.text] if ln.style == "row" else _wrap(ln.text, font, size, g.width)
        if used + len(phys) > capacity and pages_idx[-1]:
            pages_idx.append([])
            used = 0
        pages_idx[-1].append((i, phys))
        used += len(phys)

    n = len(pages_idx)
    out = LaidOut(doc.doc_id, doc.doc_type, g, [], [])
    for p, items in enumerate(pages_idx, start=1):
        # (logical line index, page text) in page order; header lines use index -1 - k
        entries: list[tuple[int | None, str, str, tuple[str, ...], list[str]]] = []
        if fax_line:
            fax = fax_line.replace("{i}", str(p)).replace("{n}", str(n))
            entries.append((None, fax, "small", (), [fax]))
        for k, h in enumerate(doc.header):
            entries.append((-1 - k, h, "small", (), [h]))
        for i, phys in items:
            ln = lines_in[i]
            entries.append((i, ln.text, ln.style, ln.cells, phys))
        footer = doc.footer_style.format(i=p, n=n)
        entries.append((None, footer, "small", (), [footer]))

        offset, texts, lines = 0, [], []
        for idx, text, style, cells, phys in entries:
            if idx is not None:
                out.line_pos.setdefault(idx, []).append((p, offset))
            texts.append("\n".join(phys))
            lines += [PhysLine(t, style, cells if style == "row" else ()) for t in phys]
            offset += len(text) + 1
        out.pages.append(lines)
        out.page_texts.append("\n".join(texts))
    return out


def render_text_pdf(laid: LaidOut, path: Path) -> None:
    g = laid.geometry
    c = canvas.Canvas(str(path), pagesize=letter, invariant=1)
    c.setTitle(laid.doc_id)
    height = float(letter[1])
    for page in laid.pages:
        y = height - g.margin
        for ln in page:
            font, size = _font_for(ln.style, g)
            c.setFont(font, size)
            if ln.style == "row" and ln.cells:
                col = g.width / len(ln.cells)
                for k, cell in enumerate(ln.cells):
                    c.drawString(g.margin + k * col, y, cell)
            else:
                c.drawString(g.margin, y, ln.text)
            y -= g.leading
        c.showPage()
    c.save()


def _scan_page(img: Image.Image, rng: random.Random) -> Image.Image:
    """Deterministic scan artifacts: skew, specks, blur, uneven contrast."""
    img = img.convert("L")
    img = img.rotate(rng.uniform(-1.4, 1.4), resample=Image.Resampling.BICUBIC, fillcolor=255)
    draw = ImageDraw.Draw(img)
    w, h = img.size
    for _ in range(rng.randint(250, 700)):
        x, y = rng.randrange(w), rng.randrange(h)
        r = rng.choice((1, 1, 1, 2))
        draw.ellipse((x, y, x + r, y + r), fill=rng.randint(0, 120))
    for _ in range(rng.randint(0, 2)):  # faint fax streaks
        y = rng.randrange(h)
        draw.line((0, y, w, y), fill=rng.randint(170, 215), width=1)
    img = img.filter(ImageFilter.GaussianBlur(rng.uniform(0.35, 0.8)))
    img = ImageEnhance.Contrast(img).enhance(rng.uniform(0.75, 1.05))
    return ImageEnhance.Brightness(img).enhance(rng.uniform(0.95, 1.06))


def render_scanned_pdf(laid: LaidOut, path: Path, rng: random.Random, dpi: int = 200) -> None:
    """Image-only PDF: render the text PDF, add scan artifacts, embed bilevel (CCITT G4) pages."""
    buf = io.BytesIO()
    tmp = path.with_suffix(".tmp.pdf")
    render_text_pdf(laid, tmp)
    pdf = pdfium.PdfDocument(str(tmp))
    images = []
    for page in pdf:
        bitmap = page.render(scale=dpi / 72, grayscale=True)
        threshold = rng.randint(145, 175)
        gray = _scan_page(bitmap.to_pil(), rng)
        bw = gray.point(lambda v, th=threshold: 255 if v > th else 0)
        images.append(bw.convert("1", dither=Image.Dither.NONE))
    pdf.close()
    tmp.unlink()
    fixed = time.gmtime(1767225600)  # 2026-01-01; no wall-clock dates, so bytes reproduce
    images[0].save(
        buf,
        "PDF",
        save_all=True,
        append_images=images[1:],
        resolution=dpi,
        creationDate=fixed,
        modDate=fixed,
    )
    path.write_bytes(buf.getvalue())
