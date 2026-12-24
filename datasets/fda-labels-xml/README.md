# FDA drug labels, 50 drugs, structured XML

Prescribing information for 50 brand-name drugs such as Keytruda, Ozempic and Eliquis, in the FDA's structured label format (SPL). Uses, dosing, warnings, side effects, interactions and trial results, each section marked with an official code.

**Kind:** real. **Difficulty:** medium to hard. **Licence:** Unclear: written by the manufacturers, published by the National Library of Medicine.

## Files

`raw/` is empty in this repo. A download puts 50 XML files there, named by brand. `downloads.toml` pins each one to a version and SHA-256.

**Five-label subset:** ollama-fda-label-rag uses `eliquis`, `xarelto`, `ozempic`, `jardiance` and `biktarvy` at these same versions. Small enough for local models.

## Get the labels

**Never commit these files,** here or in another project. They are free to download, but their owner doesn't clearly allow republishing: see [SOURCE.md](SOURCE.md).

**Into another project,** without cloning this repo:

```bash
COMMIT=$(git ls-remote https://github.com/seanreed1111/rag-source-datasets refs/heads/main | cut -f1)
RAG_DATA="git+https://github.com/seanreed1111/rag-source-datasets@$COMMIT"
uvx --from "$RAG_DATA" rag-data fetch fda-labels-xml --to data/rag
```

**Into a clone of this repo,** where Git ignores them:

```bash
git clone https://github.com/seanreed1111/rag-source-datasets.git
cd rag-source-datasets
uv sync
uv run scripts/download_datasets.py fda-labels-xml
git status --short                           # prints nothing: there is nothing to commit
```

If a label has changed since, the script fetches the pinned version from the archive instead. If that fails too, it says so and leaves the file out.

## Test questions

**To load them, use [`eval_cases.jsonl`](eval_cases.jsonl):** every case in [one shape](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/eval-case-format.md). It is built from these originals:

- `evals/retrieval-cases.yaml`: 46 questions with the label and section that should come back
- `evals/answer-cases.yaml`: 31 questions, 20 of which must be refused
- `evals/five-label-smoke-questions.yaml`: 10 questions for the five-label subset

## What's easy

- A standard section order, with codes for the main sections such as the boxed warning.
- Questions usually name the drug, which narrows the search to one label.

## What's hard

- **Look-alike labels.** Ozempic, Wegovy and Rybelsus share an ingredient, as do Mounjaro and Zepbound.
- **Big tables** lose their meaning if a chunk boundary cuts through them.
- **Codes run out below the top level.** Most subsections share one "unclassified" code.
- **A near miss can do harm.** A dose for the wrong patient group reads just as well as the right one.

## Used in

- [rag-drug-prescribing-info](https://github.com/seanreed1111/rag-drug-prescribing-info)
- [ollama-fda-label-rag](https://github.com/seanreed1111/ollama-fda-label-rag)
