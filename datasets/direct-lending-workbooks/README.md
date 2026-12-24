# Direct lending portfolio workbooks

Six Excel workbooks for a fictional private credit fund: a loan list for two quarters (plus a draft of the second), financial statements for two borrowers, and a tracker of covenant tests. Built to contain the problems real finance spreadsheets have. 14 sheets, 151 data rows, 189 formulas.

**Kind:** made up. **Difficulty:** hard. **Licence:** MIT.

> **Contains a planted prompt injection.** It is there to test that a pipeline treats document text as data:
>
> - `raw/loan_tape_2026Q3_FINAL.xlsx`, sheet Loan Tape, cell L13 (hidden column)
> - `raw/loan_tape_2026Q3_draft.xlsx`, sheet Loan Tape, cell L13 (hidden column)

## Files

Six `.xlsx` files. Don't open and save them in Excel: the formulas have no saved results on purpose, and saving would add them.

## Test questions

**To load them, use [`eval_cases.jsonl`](eval_cases.jsonl):** every case in [one shape](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/eval-case-format.md). It is built from these originals:

- `evals/answer_key.json`: 15 questions with expected values, the cells an answer must cite, and the conflicts it must report

## What's easy

- Small enough to check every answer by hand.

## What's hard

- **Formulas have no saved results,** so the reader has to calculate them.
- **Units change between files:** basis points and percent, thousands and whole dollars.
- **Notes change the answer.** A covenant says "BREACH", but a cell note says the default was waived.
- **One borrower has several names,** and quarters don't line up between borrowers.
- **A draft contradicts the final file,** and a hidden sheet is out of date.

## Used in

- [lunar-harness](https://github.com/seanreed1111/lunar-harness)
