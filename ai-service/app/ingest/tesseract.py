"""OCR with the Tesseract command-line program (open source, runs locally).

Tesseract is called as a subprocess with an image file; text comes from its plain-text output and
the confidence is the mean of its per-word confidences (TSV output). No data leaves the machine.
Ported from ai-layer `priorauth/ingest/tesseract.py` (tag `archive/ai-layer-snapshot`).
"""

from __future__ import annotations

import csv
import subprocess
import tempfile
from functools import cached_property
from pathlib import Path

from PIL import Image

from app.config import Settings
from app.ingest.pdf import IngestError, OcrResult


class TesseractOcr:
    def __init__(self, settings: Settings) -> None:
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
        """OCR one page. A crash, timeout or unreadable output raises IngestError (one document).

        A missing or broken program fails in `name` (FileNotFoundError or CalledProcessError), read
        first here: that is a setup error for every document, so it stops the run, not recorded.
        """
        _ = self.name
        try:
            return self._recognize(image)
        except subprocess.CalledProcessError as e:
            err = (e.stderr or b"").decode(errors="replace").strip()[:200]
            raise IngestError(f"tesseract exited with code {e.returncode}: {err}") from e
        except subprocess.TimeoutExpired as e:
            raise IngestError(f"tesseract timed out after {self._s.ocr_timeout_s} s") from e
        except (OSError, UnicodeDecodeError, ValueError) as e:
            raise IngestError(f"tesseract output unreadable: {e}") from e

    def _recognize(self, image: Image.Image) -> OcrResult:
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
