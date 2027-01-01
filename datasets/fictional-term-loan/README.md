# Fictional term loan and its twelve amendments

A credit agreement of an invented logistics company and the twelve amendments that change it over five and a half years. 13 short HTML filings, a few hundred words each, with every change to seven tracked terms written down as the right answer. It is a small stand-in for [quantum-term-loan](../quantum-term-loan/): the same kind of problem, with answers that are known exactly and nothing to download.

**Kind:** made up. **Difficulty:** medium to hard. **Licence:** MIT.

## Files

`raw/` holds 13 `.htm` files named by date, so they sort in the order they were signed. Each section has its number as an `id`.

| Filing | What it does |
|---|---|
| Credit Agreement, March 2021 | Sets all seven terms for the Term Loan |
| First Amendment, November 2021 | Two margins for two periods |
| Second Amendment, May 2022 | Relaxes the leverage and liquidity covenants, from a later day than its own |
| Third Amendment, October 2022 | Changes none of the terms: a waiver and an address |
| Fourth Amendment, March 2023 | A redline: LIBOR becomes Term SOFR, and two margins become one |
| Fifth Amendment, September 2023 | Adds a second loan with a maturity date and margin of its own |
| Sixth Amendment, February 2024 | Extends the first loan, and starts the prepayment premium again |
| Seventh Amendment, June 2024 | A new agent, and a shorter deadline for reports from a later day |
| Eighth Amendment, November 2024 | A higher margin, part of it added to the debt for a while |
| Ninth Amendment, April 2025 | A redline: deletes one covenant and tightens the other |
| Tenth Amendment, September 2025 | Relaxes a covenant, but only once a condition is met |
| Eleventh Amendment, February 2026 | Extends the second loan, and repeats the date of the first |
| Twelfth Amendment, August 2026 | Extends the first loan and lowers its margin, each from a day of its own |

## The tracked terms

| `term_key` | What it is | `kind` of its value | For each loan? |
|---|---|---|---|
| `maturity_date` | When the loan has to be repaid | `maturity` | Yes |
| `applicable_margin` | What is added to the interest rate index | `rate_steps` | Yes |
| `prepayment_premium` | The charge for repaying early | `percent_steps` | Yes |
| `max_leverage_ratio` | The most debt, as a multiple of earnings | `ratio_steps` | No |
| `minimum_liquidity` | The least cash, and when it is tested | `tested_amount` | No |
| `monthly_report_deadline` | Business days after the end of a month | `business_days` | No |
| `administrative_agent` | Who runs the loan for the lender | `names` | No |

The loans are called `term`, and from the Fifth Amendment on also `delayed-draw`. Terms of the whole loan use `all`.

## Test questions

**To load them, use [`eval_cases.jsonl`](eval_cases.jsonl):** 13 cases, one for each filing, in [one shape](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/eval-case-format.md). Each asks which terms the filing changes, and `expected_answer` lists [every change](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/eval-case-format.md#changes-to-loan-terms) with the value before and after, the first day it applies, and the words that say so. They are built from `evals/cases.jsonl`.

The same author wrote the filings and the answers. A session that didn't write them then worked the answers out from the filings alone, and the two were compared.

## What's easy

- Short filings with numbered sections, and one sentence for each change.
- Nothing to download, and no scans or tables.

## What's hard

- **Old and new text run together.** Two filings are redlines. Plain extraction of the Fourth Amendment gives "LIBORTerm SOFR".
- **The newest mention isn't always a change.** Some filings repeat terms that stay as they are, or say what a term is today.
- **Two loans with the same terms.** An amendment for one says that the other doesn't change.
- **Dates differ.** A change can apply from a later day than the filing's own date, or only once a condition is met.
- **Values come in steps,** for periods that have to be worked out from "after that".

## Used in

- [durable-loan-agent-mcp-hitl](https://github.com/seanreed1111/durable-loan-agent-mcp-hitl)
