"""OCR with the Tesseract command-line program (open source, runs locally).

Tesseract is called as a subprocess with an image file; text comes from its plain-text output and
the confidence is the mean of its per-word confidences (TSV output). No data leaves the machine.
"""

from __future__ import annotations

import csv
import subprocess
import tempfile
from functools import cached_property
from pathlib import Path

from PIL import Image

from priorauth.config import IngestSettings
from priorauth.ingest.pdf import OcrResult


class TesseractOcr:
    def __init__(self, settings: IngestSettings) -> None:
        self._s = settings

    @cached_property
    def name(self) -> str:
        out = subprocess.run(
            [self._s.tesseract_cmd, "--version"],
            capture_output=True,
            text=True,
            check=True,
            timeout=self._s.ocr_timeout_s,
        )
        first = (out.stdout or out.stderr).splitlines()[0].strip()
        return f"{first} (psm {self._s.tesseract_psm}, lang {self._s.tesseract_lang})"

    def recognize(self, image: Image.Image) -> OcrResult:
        with tempfile.TemporaryDirectory() as tmp:
            src, base = Path(tmp) / "page.png", Path(tmp) / "out"
            image.save(src)
            subprocess.run(
                [
                    self._s.tesseract_cmd,
                    str(src),
                    str(base),
                    "--psm",
                    str(self._s.tesseract_psm),
                    "-l",
                    self._s.tesseract_lang,
                    "txt",
                    "tsv",
                ],
                capture_output=True,
                check=True,
                timeout=self._s.ocr_timeout_s,
            )
            text = base.with_suffix(".txt").read_text(encoding="utf-8")
            confidence = _mean_word_confidence(base.with_suffix(".tsv"))
        lines = [line.rstrip() for line in text.replace("\f", "").split("\n")]
        return OcrResult(text="\n".join(lines).strip("\n"), confidence=confidence)


def _mean_word_confidence(tsv: Path) -> float | None:
    with tsv.open(encoding="utf-8", newline="") as fh:
        rows = csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE)
        confs = [
            float(r["conf"])
            for r in rows
            if r.get("text", "").strip() and float(r.get("conf", "-1")) >= 0
        ]
    return round(sum(confs) / len(confs), 2) if confs else None
