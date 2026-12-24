# COT-SYMP ICD-10 questions

12,132 machine-generated pairs. Each question asks for the ICD-10 code of a described condition; each answer reasons its way to a code, given after `####`.

**Kind:** made up. **Difficulty:** easy. **Licence:** None stated by its author.

## Files

`raw/` is empty in this repo. A download puts one Parquet file (4 MB) there, with the columns `question` and `answer`. Reading it needs a Parquet library such as `pyarrow`.

## Get the file

**Never commit these files,** here or in another project. They are free to download, but their owner doesn't clearly allow republishing: see [SOURCE.md](SOURCE.md).

**Into another project,** without cloning this repo:

```bash
COMMIT=$(git ls-remote https://github.com/seanreed1111/rag-source-datasets refs/heads/main | cut -f1)
RAG_DATA="git+https://github.com/seanreed1111/rag-source-datasets@$COMMIT"
uvx --from "$RAG_DATA" rag-data fetch cot-symp-icd10 --to data/rag
```

**Into a clone of this repo,** where Git ignores them:

```bash
git clone https://github.com/seanreed1111/rag-source-datasets.git
cd rag-source-datasets
uv sync
uv run scripts/download_datasets.py cot-symp-icd10
git status --short                           # prints nothing: there is nothing to commit
```

## Test questions

The dataset is itself a question set, with one `train` split: `question` is the input, and the code after `####` in `answer` is the expected answer. It has no `eval_cases.jsonl`, because that would republish it.

## What's easy

- The question usually repeats the official description, so keyword search should do well.

## What's hard

- **Nobody checked the answers.** Treat a mismatch as a question about the dataset first.
- **The codes look like international ICD-10,** not the US edition, so some are not in the [US tables](../icd10-cm-code-tables/).

## Used in

- [icd10-codes](https://github.com/seanreed1111/icd10-codes)
