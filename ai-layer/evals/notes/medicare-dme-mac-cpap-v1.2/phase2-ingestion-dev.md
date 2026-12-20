# Phase 2: ingestion and OCR on dev (2026-11-21)

Dataset `cpap-ds-v3`, dev split (96 cases, 433 documents, 486 pages). Test split not ingested.
Results: [`ingest-quality-dev-cpap-ds-v3.json`](../../results/medicare-dme-mac-cpap-v1.2/ingest-quality-dev-cpap-ds-v3.json);
OCR settings sweep: [`ocr-settings-sweep-dev.json`](../../results/medicare-dme-mac-cpap-v1.2/ocr-settings-sweep-dev.json).
Engine: Tesseract 5.5.1, page segmentation mode 4, English, pages rendered at 300 dpi. Deterministic, so
one run.

## What ingestion does

`priorauth.ingest.pdf.ingest_pdf` reads each page's text layer; a page with fewer than 20 non-space
characters is rendered and sent to the OCR engine. Every page keeps its number, its text, the method
(`text_layer` or `ocr`) and, for OCR, Tesseract's mean word confidence. Settings are in
`config/settings.yaml` (`ingest`). Evaluation runs cache ingested documents under the gitignored
`.cache/ingest/`, keyed by the PDF bytes, the settings and the Tesseract version.

## Results

| Measure | Text-layer pages | OCR pages |
|---|---|---|
| Pages | 337 | 149 |
| Method matches how the page was rendered | 337 / 337 | 149 / 149 |
| Character error rate, mean (median, 90th pct, max) | 0.000 | 0.040 (0.026, 0.080, 0.319) |
| Error rate on letters and digits only, mean (median, 90th pct) | 0.000 | 0.021 (0.007, 0.058) |
| Word error rate, mean (median) | 0.000 | 0.138 (0.121) |
| Mean word confidence (Tesseract), mean | n/a | 87.8 |
| Gold field quotes found exactly | 1446 / 1446 (100%) | 87.3% of 629 |
| Gold field quotes found within a 10% error rate | 100% | 96.8% of 629 |

All text-layer pages match the source text exactly after whitespace normalization. OCR character
error rate by document type: order 0.024, problem list 0.041, office note 0.042, sleep report 0.047,
follow-up note 0.050.

Quote survival on OCR pages varies by field (exact / within 10%): physician names 100% / 100%;
evaluation visit date 96.2% / 100%; sleep test date 93.3% / 97.8%; respiratory event index
87.0% / 95.7%; recording hours 74.1% / 88.9%; comorbid conditions 36.4% / 100% (n=11);
sleep test type 41.4% / 89.7% (n=29).

## What goes wrong in OCR (inspected on dev)

- **Character confusions:** I/l/1 ("Type III" read as "Type LI", "I10" as "110"), r/n ("hypoprieas"),
  accents added ("19-Sép-1964"). This is why the ICD-coded conditions and the long device-type phrases
  rarely survive exactly.
- **Split or joined tokens:** "G47.33" read as "G47. 33", "1954-05-18" as "1954-05- 18", "7.1 h" as
  "7.1h", "1.3 h" as "1.3-h". The value is intact but the exact quote is not.
- **Stray punctuation from scan specks** (", . ; '") between words. This inflates the raw character
  error rate but rarely changes words.
- **Lines split into columns** on a few skewed pages: the worst page (character error rate 0.319) had
  long lines broken into two blocks, so "Unattended home sleep apnea test," and "Type II device (7
  channels)" ended up far apart.

## Choosing the Tesseract settings

Six settings were compared on a fixed sample of 40 dev scanned pages (236 gold quotes):

| Mode, dpi | Char. error rate | Letters+digits error rate | Quotes exact | Quotes within 10% |
|---|---|---|---|---|
| 3, 300 | 0.049 | 0.029 | 0.890 | 0.970 |
| **4, 300** | **0.043** | **0.023** | **0.890** | **0.970** |
| 6, 300 | 0.131 | 0.033 | 0.898 | 0.970 |
| 11, 300 | 0.047 | 0.037 | 0.856 | 0.979 |
| 6, 400 | 0.147 | 0.037 | 0.886 | 0.958 |
| 4, 400 | 0.054 | 0.034 | 0.856 | 0.962 |

The first pass ranked by raw character error rate and picked mode 4. Inspecting the worst page showed
that raw error rate punishes stray punctuation (mode 6 keeps lines whole but adds specks as punctuation)
more than lines split into columns (modes 3 and 4), which is the worse failure for extraction. The
selection rule was then fixed as: highest exact quote survival, with differences within one percentage
point treated as ties, broken by the letters-and-digits error rate. Mode 6 leads on exact quotes by
2 of 236 (within the tie band), and mode 4 has the lowest letters-and-digits error rate, so mode 4 stays.
**Revisit mode 6 if split lines show up among Phase 3 extraction errors.**

## What this means for Phase 3

- The model must quote the **ingested** text (OCR text on scanned pages), and grounding checks quotes
  against that text, not the source. Exact grounding is therefore still possible on OCR pages.
- Value normalization must tolerate OCR noise inside values ("G47. 33", "1.3-h", "Sép").
- Scoring evidence quotes against the answer key has to use approximate matching on OCR pages: 3.2% of
  gold quotes are not found even within a 10% error rate, so a perfect extractor would still lose some
  evidence-quote credit on scanned documents.
- Text-layer documents are a clean upper bound: ingestion loses nothing there.

## Limits

- Synthetic scans: one artifact model (skew, specks, blur, bilevel at 200 dpi). Real faxes and scans
  vary in ways this model does not cover, so these error rates are likely optimistic for real
  documents; that is an expectation, not a measurement.
- Dev only; the test split is ingested once, with the final scored run.
