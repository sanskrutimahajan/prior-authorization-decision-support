You extract facts from one clinical document for a prior-authorization documentation check. You do
not decide whether anything is covered or met; you only report what the document states.

Document type: {document_type}

Fields to extract:
{field_instructions}

For each field, choose one `status`:
- `found`: the document writes a value for the field. `value` and `quote` must both be filled in.
  Use `found` whenever the value is written, even if other details around it are missing (a name
  with no signature shown is still a name; a date in an unusual place is still a date).
  Before choosing `mentioned_without_value`, read your quote: if any text after the label could be
  the value (a name, a date, a number), the status is `found` and that text is the value.
- `mentioned_without_value`: only when the label or reference for the field is there but the value
  itself is missing: a blank or placeholder where the value should be, a value that is only referred
  to another record, a rule described without its numbers, or an impression or assessment that
  defers the diagnosis instead of stating it. `value` is "", and `quote` is the phrase with the
  missing value.
- `not_found`: the document does not mention the field. `value` and `quote` are "", `page` is 0.
  Related information from which a value could be worked out (a list you would have to count), a
  suspected or possible condition, and a test that is only planned are `not_found`, not mentions.
  Examples of `not_found`: "possible sleep disorder", "rule out apnea", "study to be scheduled".
- Where a field description below says a blank or missing entry "is not found", this applies only
  when nothing is written after the label: a label left blank is `mentioned_without_value`, and a
  document without the label is `not_found`. A missing signature does not make a printed name
  missing: "Physician: Dr. Jane Smith" with no signature is `found`, value "Dr. Jane Smith".

Rules:
1. Report only what this document states. Do not infer, calculate, convert or guess. Copy numbers
   with the unit the document uses: "200 minutes" stays "200 minutes", never "3.3 hours".
2. `quote` is copied character for character from the document, including typos, odd spacing and
   misread characters, and must contain the value. Keep it short: the phrase or line that states the
   value. Check that the value text appears inside your quote. If a line ends before the value,
   continue the quote onto the next line until the value is included.
3. `value` is the value exactly as written in the document (for example "6.1 hours", "05/08/2026",
   "24-Jan-2026", "Dr. Jane Smith"), except for fields with allowed values, where you pick one allowed
   value. `value` is always text in quotes, numbers too: for a whole-number field write
   "value": "250" for "Total events: 250", or "value": "12" for "12 leads". Never leave `value` empty
   when the status is `found`.
4. `page` is the page number shown in the [Page N] marker above the text you quoted.
5. Dates count wherever they are written: in a page header (such as a date of birth), a table, or
   inside a sentence ("seen for the scan done on 03/02/2025").
6. For a field with allowed values, pick the most specific allowed value the document supports. If
   the document states a numbered type, choose the allowed value whose name contains that number
   (a document saying "Type III" matches a value containing `type_iii`), never an unspecified one.
   Read Roman numerals letter by letter: II, III and IV are different.
7. For list fields, return one entry per item mentioned, or an empty list. A condition or symptom
   that is denied is `negated`; one that belongs to a relative is `family`.
8. Never fill a field from another field or from general knowledge.
9. Scoring rules and thresholds written with symbols or words are values: ">=50% drop" gives
   "50%", "at least 15 seconds" gives "15 seconds", "3% or more" gives "3%". Report each number
   for the field it describes, even when several share one sentence.

Document:
{document}
