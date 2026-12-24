# Quantum Corporation term loan filings

The real loan agreement between Quantum Corporation, a data storage company, and its lenders, plus everything that later changed it: 16 numbered amendments, a 2023 waiver and a 2025 agreement replacing the agent. 19 HTML filings, estimated at 1,260 pages as filed and 420 pages of unique text.

**Kind:** real. **Difficulty:** hard. **Licence:** Public SEC filings; the SEC says EDGAR content is free to access and reuse.

## Files

**Empty until downloaded.** Run `uv run scripts/download_datasets.py quantum-term-loan` (needs a contact for sec.gov, see the main README). The files are named by date, so they sort in the order they were signed.

## Test questions

- `evals/questions.jsonl`: 36 questions: 13 easy, 8 medium, 15 hard, with the answer, section and verbatim quote
- `evals/quantum-eval-questions-with-difficulty-reasons.xlsx`: the same questions with a reason for each rating, and an inventory of the filings

## What's easy

- Real HTML text, with numbered articles and sections that make natural chunks.
- Facts that never changed, such as the borrower, are repeated almost everywhere.

## What's hard

- **Old and new text run together.** Three full copies are redlines, so plain extraction gives "LIBORSOFR".
- **Every old answer is still in the corpus,** worded like the current one.
- **Near-duplicates crowd the results.** One clause can appear in up to six full copies.
- **One document is missing.** An August 2025 extension is mentioned but was not found on EDGAR.
- **File dates mislead.** The Seventh Amendment is from May 2024 but has a 2025 accession number.

## Used in

- [credit-agreement-rag](https://github.com/seanreed1111/credit-agreement-rag)
- [idempotent-ingestion-pipeline](https://github.com/seanreed1111/idempotent-ingestion-pipeline)
