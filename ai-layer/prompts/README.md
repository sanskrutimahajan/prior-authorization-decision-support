# Prompts

Prompts are versioned files, never strings in code. Service-specific prompts live in their policy pack
(generality rule 1): `packs/<payer>/<jurisdiction>/<service>/<version>/prompts/<task>-vN.md`. This
top-level folder is for prompts that are not tied to a pack (none yet).

A prompt file is never edited after it has been used in a scored run; changes get a new version.
`config/settings.yaml` (`prompts.extract_version`) selects the version. The prompt version is part of
the LLM cache key and of every run's metadata.

Current extraction prompt: `packs/medicare/dme-mac/cpap/v1.2/prompts/extract-v1.md`. The engine fills
in `{document_type}`, `{field_instructions}` (generated from the pack's `extraction/fields.yaml`) and
`{document}` (the ingested page text with `[Page N]` markers).
