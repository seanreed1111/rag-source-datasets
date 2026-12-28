# CodiEsp clinical cases with ICD-10 codes

1,000 clinical case reports from Spanish medical journals, each with diagnosis and procedure codes assigned by professional coders and the exact words that justify each code. Every case has a machine-translated English version.

**Kind:** real. **Difficulty:** hard. **Licence:** CC BY 4.0.

## Files

`raw/final_dataset_v4_to_publish/` has `train` (500 cases), `dev` (250) and `test` (250). In each: `text_files/` (Spanish), `text_files_en/` (English), and three answer files: `*D.tsv` (diagnosis codes), `*P.tsv` (procedure codes) and `*X.tsv` (codes with the supporting text and its position).

## Test questions

**To load them, use [`eval_cases.jsonl`](eval_cases.jsonl):** every case in [one shape](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/eval-case-format.md). It is built from these originals:

- the `*D.tsv` files (diagnosis codes) and the English texts in `raw/`. The procedure codes and evidence positions are in the other `.tsv` files.

**To test search instead of coding,** build 761 search questions from the same codes: the question is a code's official US description, and the right answers are the reports that carry the code. They are not in `eval_cases.jsonl`. [How they were built](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/how-the-clinical-search-questions-were-built.md) has the steps, a short script and the limits to know first.

## What's easy

- Professional gold labels with evidence, so you can score both the code and the reason.

## What's hard

- **Many codes per case,** and a long tail of rare ones.
- **A code doesn't always mean that the patient has the condition.** Coders also marked conditions that a report rules out. All five reports with `a48.1` (Legionnaires' disease) mention only a test for it that came back negative. [How common this is](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/how-the-clinical-search-questions-were-built.md#a-code-can-mean-tested-for-not-has-it).
- **The translation loses words.** Three of those five no longer name Legionella in English.
- **Evidence positions refer to the Spanish text,** not the translation.
- **The codes come from the Spanish edition as of 2020,** so some differ from the [April 2026 tables](../icd10-cm-code-tables/). They are lowercase with a dot (`n44.8`).

## Used in

- [icd10-codes](https://github.com/seanreed1111/icd10-codes)
