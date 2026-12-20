# Policy snapshots

Hashed copies of the source policy text, listed in `manifest.json` (source URL, retrieval date,
SHA-256 of the source file and of the saved text). Every confirmed `sentence` in a checklist must be
found verbatim (after whitespace normalisation) in the snapshot it cites; a contract test enforces it.

| Document | File | Status |
|---|---|---|
| NCD 240.4, Rev. 96 (effective 2008-03-13) | `ncd-240.4-rev96.txt` | saved 2026-11-19 |
| LCD L33718 (PAP devices for OSA) | n/a | pending: CMS Medicare Coverage Database blocked automated fetch |

Snapshots are never edited. A new policy revision gets a new file and a new checklist version.
