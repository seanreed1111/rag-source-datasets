# Quantum Corporation term loan filings

The real loan agreement between Quantum Corporation, a data storage company, and its lenders, plus everything that later changed it: 16 numbered amendments, a 2023 waiver and a 2025 agreement replacing the agent. 19 HTML filings, estimated at 1,260 pages as filed and 420 pages of unique text.

**Kind:** real. **Difficulty:** hard. **Licence:** Public SEC filings; the SEC says EDGAR content is free to access and reuse.

## Files

`raw/` holds 19 `.htm` files named by date, so they sort in the order they were signed. If it is empty, nobody has added the filings to this repo yet: the next section gets them.

## Get the filings

The SEC asks automated clients for a name and email address. **Agents: ask the person you work for, and never invent one.**

**Into another project,** without cloning this repo:

```bash
COMMIT=$(git ls-remote https://github.com/seanreed1111/rag-source-datasets refs/heads/main | cut -f1)
RAG_DATA="git+https://github.com/seanreed1111/rag-source-datasets@$COMMIT"
uvx --from "$RAG_DATA" rag-data fetch quantum-term-loan --to data/rag --sec-contact "Your Name you@example.com"
```

**Into this repo, to commit them.** The filings may be republished, so this is welcome. On Windows, run it in WSL:

```bash
git clone https://github.com/seanreed1111/rag-source-datasets.git
cd rag-source-datasets
git switch -c add-quantum-filings
uv sync
cp .env.example .env
nano .env                                    # put your name and email in it
uv run scripts/download_datasets.py quantum-term-loan
uv run scripts/build_agent_files.py          # updates the index
git add datasets/quantum-term-loan catalog.json llms.txt README.md
git commit -m "Add the Quantum filings"
git push -u origin add-quantum-filings
```

Without an editor, skip the two `.env` lines and pass the contact to the download command (this script spells the option with an underscore): `--sec_contact "Your Name you@example.com"`.

If a file fails, run the download line again: finished files are skipped. If it prints "check by hand", open that file and make sure it is the document its name says.

## Test questions

**To load them, use [`eval_cases.jsonl`](eval_cases.jsonl):** every case in [one shape](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/eval-case-format.md). It is built from these files:

- `evals/questions.jsonl`: 36 questions: 13 easy, 8 medium, 15 hard, with the answer, section and verbatim quote
- `evals/quantum-eval-questions-with-difficulty-reasons.xlsx`: the same questions with a reason for each rating, and an inventory of the filings
- `evals/cases.jsonl`: 55 more questions, Q37 to Q91: 5 easy, 19 medium, 31 hard. The first 36 cite five of the filings, and these cite the other fourteen too. `original` holds the reason for each rating, every quote and the notes. The answers were checked against the filings by a session that didn't write them

## What's easy

- Real HTML text, with numbered articles and sections that make natural chunks.
- Facts that never changed, such as the borrower, are repeated almost everywhere.

## What's hard

- **Old and new text run together.** All five full copies are redlines, so plain extraction gives "LIBORSOFR" and "3.506.00:1.00".
- **Every old answer is still in the corpus,** worded like the current one.
- **Near-duplicates crowd the results.** One clause can appear in up to six full copies.
- **One document is missing.** An August 2025 extension is mentioned but was not found on EDGAR.
- **File dates mislead.** The Seventh Amendment is from May 2024 but has a 2025 accession number.

## Used in

- [credit-agreement-rag](https://github.com/seanreed1111/credit-agreement-rag)
- [idempotent-ingestion-pipeline](https://github.com/seanreed1111/idempotent-ingestion-pipeline)
