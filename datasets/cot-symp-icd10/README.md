# COT-SYMP ICD-10 questions

12,132 machine-generated pairs. Each question asks for the ICD-10 code of a described condition; each answer reasons its way to a code, given after `####`.

**Kind:** made up. **Difficulty:** easy. **Licence:** None stated by its author.

## Files

**Not in the repo**, because its author states no licence (see [SOURCE.md](SOURCE.md)). Run `uv run scripts/download_datasets.py cot-symp-icd10`.

## Test questions

The dataset is itself a question set, with one `train` split.

## What's easy

- The question usually repeats the official description, so keyword search should do well.

## What's hard

- **Nobody checked the answers.** Treat a mismatch as a question about the dataset first.
- **The codes look like international ICD-10,** not the US edition, so some are not in the [US tables](../icd10-cm-code-tables/).

## Used in

- [icd10-codes](https://github.com/seanreed1111/icd10-codes)
