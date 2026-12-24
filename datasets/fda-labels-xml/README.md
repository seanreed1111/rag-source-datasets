# FDA drug labels, 50 drugs, structured XML

Prescribing information for 50 brand-name drugs such as Keytruda, Ozempic and Eliquis, in the FDA's structured label format (SPL). Uses, dosing, warnings, side effects, interactions and trial results, each section marked with an official code.

**Kind:** real. **Difficulty:** medium to hard. **Licence:** Unclear: written by the manufacturers, published by the National Library of Medicine.

## Files

**Not in the repo**, because the reuse terms are unclear (see [SOURCE.md](SOURCE.md)). Run `uv run scripts/download_datasets.py fda-labels-xml`. Each label is pinned to a version and SHA-256.

**Five-label subset:** ollama-fda-label-rag uses `eliquis`, `xarelto`, `ozempic`, `jardiance` and `biktarvy` at these same versions. Small enough for local models.

## Test questions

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
