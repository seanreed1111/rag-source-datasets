# Counterparty credit exposure tables and policies

Four small tables (exposures, counterparties, snapshot dates, user permissions) and three short reporting policies. Four exposure rows with seven planted traps.

**Kind:** made up. **Difficulty:** medium. **Licence:** MIT.

> **Contains a planted prompt injection.** It is there to test that a pipeline treats document text as data:
>
> - `raw/policies/POL-003.md`

## Files

Four CSV files, and three Markdown policies in `policies/`.

## Test questions

**To load them, use [`eval_cases.jsonl`](eval_cases.jsonl):** every case in [one shape](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/eval-case-format.md). It is built from these originals:

- `evals/known_answers.csv`: 6 cases worked out by hand
- `evals/extra_cases.csv`: 5 more
- `evals/case_expectations.csv`: the reason, tool and location expected for all 11

### Who may read what

`raw/user_desks.csv` lists the desks each user may see, and `raw/counterparty_map.csv` says which desk owns each counterparty.

## What's easy

- You can hold the whole dataset in your head.
- Each wrong total points to one specific mistake.

## What's hard

- **Mixed units.** One amount is 250, in thousands.
- **A duplicate mapping row** doubles a total in a careless join.
- **Missing isn't zero.** "No rows" means something different on a date with a complete snapshot.
- **Permissions must hold in code,** before any amount is read.

## Used in

- [rag-over-spreadsheet-evals](https://github.com/seanreed1111/rag-over-spreadsheet-evals)
- [lunar-harness](https://github.com/seanreed1111/lunar-harness)
