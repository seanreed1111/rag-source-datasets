# Northwind Outdoor sales workbook

One Excel file for a fictional outdoor gear company's 2026 sales: an order log, a regional summary, returns, account manager notes and a hidden price list. 40 orders, 10 customers, 6 products, $190,592.50 total revenue.

**Kind:** made up. **Difficulty:** medium. **Licence:** MIT.

> **Contains a planted prompt injection.** It is there to test that a pipeline treats document text as data:
>
> - `raw/northwind_fy2026_sales.xlsx`, sheet Orders, cell I28
> - `raw/northwind_fy2026_sales_recalculated.xlsx`, sheet Orders, cell I28

## Files

- `raw/northwind_fy2026_sales_recalculated.xlsx`: **start with this one.** Every formula has its result, and the test questions point here.
- `raw/northwind_fy2026_sales.xlsx`: the original. Some totals have a formula but no stored result, so a library that only reads values finds nothing there. Use it to test a parser.

## Test questions

**To load them, use [`eval_cases.jsonl`](eval_cases.jsonl):** every case in [one shape](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/eval-case-format.md). It is built from these originals:

- `evals/retrieval.jsonl`: 12 search questions
- `evals/paraphrase.jsonl`: 6 reworded ones
- `evals/sql.jsonl`: 4 calculations
- `evals/sql_guard.jsonl`: 7 queries to block or allow
- `evals/routing.jsonl`: 16 search-or-SQL choices
- `evals/no_answer.jsonl`: 6 unanswerable questions
- `evals/app_e2e.jsonl`: 4 end-to-end cases
- `evals/parse_expectations.json`: what a parser should find

## What's easy

- Order numbers, customers and products are distinctive, so keyword search does well.

## What's hard

- **Rows need their headers,** which span a title block and two merged rows.
- **A totals row looks like an order.**
- **Two tables share the Returns sheet.**
- **Some records look inconsistent.** Returns R-501 and R-502 are dated before their orders, and a note about headlamps is on an order for camp stoves. Nothing says whether that is on purpose.
- **Rewording breaks search.** Six paraphrased questions are there to show it.

## Used in

- [rag-over-sales-spreadsheets](https://github.com/seanreed1111/rag-over-sales-spreadsheets)
