"""Turn values as written into canonical values, driven by the field's type and pack configuration.

Dates become ISO strings; numbers are converted to the field's canonical unit using the pack's unit
spellings; integers must be whole; categories map synonyms to canonical names; person names lose
titles and credentials. Light OCR repair (accents, spaces inside numbers and dates) comes first.
A value that cannot be parsed raises `NormalizationError`, so the caller can report "not found".
"""

from __future__ import annotations

import datetime as dt
import re
import unicodedata

from priorauth.schemas.fields import FieldDef, FieldType

Value = str | int | float


class NormalizationError(ValueError):
    pass


_MONTHS = {
    m: i
    for i, names in enumerate(
        [
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        ],
        start=1,
    )
    for m in names
}
_NUM = r"-?\d+(?:\.\d+)?"


def ocr_clean(text: str) -> str:
    """Strip accents and close spaces inside numbers and dates ("G47. 33", "05- 18")."""
    text = "".join(
        ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)
    )
    text = re.sub(r"(?<=\d)\s*([./-])\s*(?=\d)", r"\1", text)
    return " ".join(text.split())


def parse_date(raw: str, pivot: int) -> str:
    s = ocr_clean(raw).lower().replace(",", " ")
    s = " ".join(s.split())
    patterns: list[tuple[str, str]] = [
        (r"(\d{4})-(\d{1,2})-(\d{1,2})", "ymd"),
        (r"(\d{1,2})/(\d{1,2})/(\d{4})", "mdy"),
        (r"(\d{1,2})/(\d{1,2})/(\d{2})(?!\d)", "mdy2"),
        (r"(\d{1,2})-([a-z]{3,9})-(\d{4})", "dmony"),
        (r"([a-z]{3,9})\.? (\d{1,2}) (\d{4})", "mondy"),
        (r"(\d{1,2}) ([a-z]{3,9}) (\d{4})", "dmony"),
    ]
    for pat, kind in patterns:
        m = re.search(pat, s)
        if not m:
            continue
        a, b, c = m.groups()
        try:
            if kind == "ymd":
                d = dt.date(int(a), int(b), int(c))
            elif kind == "mdy":
                d = dt.date(int(c), int(a), int(b))
            elif kind == "mdy2":
                yy = int(c)
                d = dt.date(2000 + yy if yy <= pivot else 1900 + yy, int(a), int(b))
            elif kind == "dmony":
                d = dt.date(int(c), _MONTHS[b], int(a))
            else:
                d = dt.date(int(c), _MONTHS[a], int(b))
        except (ValueError, KeyError):
            continue
        return d.isoformat()
    raise NormalizationError(f"no date in {raw!r}")


def _unit_factor(text: str, f: FieldDef) -> tuple[float | None, str | None]:
    """Factor of the unit written right after the first number in `text`, if any."""
    aliases = sorted(f.unit_aliases, key=len, reverse=True)
    if not aliases:
        return None, None
    alts = "|".join(re.escape(a) for a in aliases)
    m = re.search(rf"{_NUM}[\s\-:]*({alts})(?![A-Za-z])", text, re.IGNORECASE)  # "1.3-h" (OCR)
    if not m:
        return None, None
    written = m.group(1).lower()
    for a in aliases:
        if a.lower() == written:
            return f.unit_aliases[a], a
    return None, None  # pragma: no cover - the regex only matches listed aliases


_LEAD = re.compile(r"^[\s:;{(\[<>=~≥≤]*(?:about|approx\.?|approximately)?\s*")


def _leading_number(raw: str) -> re.Match[str] | None:
    """A value must start with its number ("{7}", ">=30%" are fine; "airflow ... SpO2" is not)."""
    s = _LEAD.sub("", ocr_clean(raw), count=1)
    return re.match(_NUM, s)


def parse_number(raw: str, f: FieldDef, quote: str = "") -> tuple[float, list[str]]:
    s = ocr_clean(raw)
    m = _leading_number(raw)
    if not m:
        raise NormalizationError(f"no number in {raw!r}")
    number = float(m.group(0))
    flags: list[str] = []
    factor, _ = _unit_factor(s, f)
    if factor is None and quote:
        q = ocr_clean(quote)
        if re.search(rf"(?<![\d.]){re.escape(m.group(0))}(?![\d])", q):
            idx = q.find(m.group(0))
            factor, _ = _unit_factor(q[idx:], f)
    if factor is None:
        factor = 1.0
        if f.unit:
            flags.append("unit_assumed")
    value = round(number * factor, 3)
    return value, flags


def parse_integer(raw: str) -> int:
    m = _leading_number(raw)
    if not m or "." in m.group(0):
        raise NormalizationError(f"no whole number in {raw!r}")
    return int(m.group(0))


_CREDENTIAL = re.compile(
    r"^(md|do|np|pa|pa-c|phd|rn|aprn|fnp|dnp|mbbs|facp|d-absm|diplomate)\b", re.IGNORECASE
)


def parse_person_name(raw: str) -> str:
    s = ocr_clean(raw)
    head, _, tail = s.partition(",")
    tail = tail.strip()
    if tail and not _CREDENTIAL.match(tail.lstrip("\u2018\u2019'\" ")):
        # "Okafor, Helen" or "Okafor, Helen MD": last name first
        given = tail.split(",")[0]
        given = re.sub(r"\s+(md|do|np|pa|phd)\.?$", "", given, flags=re.IGNORECASE)
        s = f"{given} {head}"
    else:
        s = head  # "Dr. Jane Smith, MD": credentials follow the comma
    s = re.sub(r"^(dr|doctor)\.?\s+", "", s.strip(), flags=re.IGNORECASE)
    s = re.sub(r"\s+(md|do|np|pa|phd)\.?$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"[^A-Za-z' -]", "", s).strip(" -")
    if not s:
        raise NormalizationError(f"no name in {raw!r}")
    return " ".join(w[:1].upper() + w[1:] for w in s.split())


def parse_category(raw: str, f: FieldDef) -> str:
    key = " ".join(raw.lower().split())
    for canonical, synonyms in f.categories.items():
        if key == canonical.lower() or key in (s.lower() for s in synonyms):
            return canonical
    raise NormalizationError(f"{raw!r} is not an allowed value for {f.id}")


def normalize_value(raw: str, f: FieldDef, quote: str, pivot: int) -> tuple[Value, list[str]]:
    """Canonical value and flags; raises NormalizationError if the value cannot be parsed."""
    if not raw.strip():
        raise NormalizationError("empty value")
    flags: list[str] = []
    value: Value
    if f.type is FieldType.DATE:
        value = parse_date(raw, pivot)
    elif f.type is FieldType.NUMBER:
        value, flags = parse_number(raw, f, quote)
    elif f.type is FieldType.INTEGER:
        value = parse_integer(raw)
    elif f.type is FieldType.CATEGORY:
        value = parse_category(raw, f)
    elif f.type is FieldType.TEXT:
        value = parse_person_name(raw) if f.normalize_as == "person_name" else " ".join(raw.split())
    else:
        raise NormalizationError(f"{f.id}: findings are normalized item by item")
    if f.plausible_range and isinstance(value, int | float):
        lo, hi = f.plausible_range
        if not lo <= value <= hi:
            raise NormalizationError(f"{value} outside plausible range {lo}-{hi} for {f.id}")
    return value, flags


def item_in_quote(item: str, f: FieldDef, quote: str) -> bool:
    """A findings item needs a quote that names it: its canonical name or a listed synonym."""
    q = ocr_clean(quote).lower()
    return any(term.lower() in q for term in [item, *f.categories.get(item, [])])


def value_in_quote(raw: str, value: Value, f: FieldDef, quote: str, pivot: int) -> bool:
    """Does the quote actually state this value? Guards against a quote of one thing and a value
    of another."""
    q = ocr_clean(quote).lower()
    if f.type in (FieldType.NUMBER, FieldType.INTEGER):
        # token boundaries: "3.4" must not match inside "23.4"
        m = _leading_number(raw)
        return bool(m and re.search(rf"(?<![\d.]){re.escape(m.group(0))}(?![\d])", q))
    if ocr_clean(raw).lower() in q:
        return True
    if f.type is FieldType.DATE:
        try:
            return parse_date(quote, pivot) == value
        except NormalizationError:
            return False
    if f.type is FieldType.TEXT:
        return all(tok.lower() in q for tok in str(value).split())
    return True  # categories: the quote supports a judgment, not a literal string
