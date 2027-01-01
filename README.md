# rag-source-datasets

The source documents, tables and test questions behind my retrieval-augmented generation (RAG) projects, in one place, ready for people and AI coding agents to build and test new ones with.

## Why this exists

A RAG system answers questions from a set of documents instead of from what an AI model happens to remember. How well it works depends mostly on those documents, and a tidy sample hides the problems that matter: contracts where the old and new terms sit side by side, spreadsheets where a hidden note changes the answer, near-identical drug labels where a mix-up could hurt someone.

While building RAG projects I collected or wrote data with those problems, and it ended up scattered across nine repositories. This one brings it together. Each dataset says what it is, where it came from, who owns it, and what makes it easy or hard. Most come with test questions, so a new project can measure itself from its first day, and an AI coding agent can find, fetch and check any of it with one command.

## Tech stack at a glance

This is mostly data. A small command-line tool hands it out, and a few scripts keep it honest.

| Technology | Version | Why it was chosen |
|---|---|---|
| Python | 3.13 or newer | The language of the projects that use this data |
| uv | 0.11 or newer | Runs the `rag-data` tool from a pinned commit with no setup; also manages Python and packages |
| httpx2 | 2.18.1 | Async HTTP client for files that have to be downloaded |
| Pydantic, pydantic-settings | 2.14.4, 2.16.4 | Check the catalog and test cases; read settings and command-line options |
| pytest, Ruff, ty | 9.2.0, 0.17.8, 1.5.0 | Tests, lint and format, type checks |
| GitHub Actions, gitleaks, zizmor | 8.30.1, 1.33.1 (the last two) | Check every file's checksum, scan for secrets, audit the workflow itself |
| beads (`bd`) | 1.4.2 | Tracks open work inside the repo |

## The datasets

<!-- table built by scripts/build_agent_files.py: do not edit -->
| Dataset | What it is | Difficulty | Test cases | Raw files here? |
|---|---|---|---|---|
| [quantum-term-loan](datasets/quantum-term-loan/) | The 2021 loan agreement and its 18 later amendments, waiver and agency documents | Hard | 91 | Not yet: download first |
| [fictional-term-loan](datasets/fictional-term-loan/) | A short credit agreement and 12 amendments of an invented borrower, with every change to its terms | Medium to hard | 13 | Yes |
| [fda-labels-xml](datasets/fda-labels-xml/) | The official prescribing information for 50 top-selling drugs, with section codes | Medium to hard | 87 | No: terms unclear |
| [fda-labels-pdf](datasets/fda-labels-pdf/) | The PDF version of the drug labels, as first used in February 2026 | Hard | None | No: terms unclear |
| [icd10-cm-code-tables](datasets/icd10-cm-code-tables/) | All 74,719 billable US diagnosis codes, their hierarchy and the index | Medium | None | Yes |
| [codiesp-clinical-cases](datasets/codiesp-clinical-cases/) | 1,000 published clinical cases in Spanish, with a machine-translated English version, coded by professionals | Hard | 1000 | Yes |
| [cot-symp-icd10](datasets/cot-symp-icd10/) | 12,132 generated questions that ask for the ICD-10 code of a condition | Easy | None | No: terms unclear |
| [mdace-code-evidence](datasets/mdace-code-evidence/) | Which characters of 354 hospital charts justify each billing code, without the charts | Hard | None | Yes |
| [direct-lending-workbooks](datasets/direct-lending-workbooks/) | Loan lists, borrower financials and covenant tests of a fictional credit fund | Hard | 15 | Yes |
| [northwind-sales-workbook](datasets/northwind-sales-workbook/) | A year of orders, returns and account notes of a fictional outdoor shop | Medium | 55 | Yes |
| [counterparty-exposure](datasets/counterparty-exposure/) | Who owes a fictional credit desk how much, who may see it, and three policies | Medium | 11 | Yes |
| [online-shop-database](datasets/online-shop-database/) | Customers, products and orders for an agent that writes SQL | Easy | 56 | Yes |
| [brightline-pdfs](datasets/brightline-pdfs/) | Four short PDFs from a fictional data services company | Easy | None | Yes |
| [seven-kingdoms-laws](datasets/seven-kingdoms-laws/) | A linked legal code for a fantasy realm, with two restricted files | Medium | 35 | Yes |
| [company-knowledge-base](datasets/company-knowledge-base/) | Eight one-page documents of a fictional software company, from public FAQ to HR-only salaries | Easy | 13 | Yes |
| [research-blog-summaries](datasets/research-blog-summaries/) | Three short summaries of AI research topics, for a first RAG lesson | Easy | None | Yes |
<!-- end of built table -->

Difficulty is my judgment of how hard it is to retrieve correct answers, not a measured score. [`catalog.json`](catalog.json) holds the same index for programs, with tags, licences, sizes and paths.

One more question set isn't in the table: 761 searches over the clinical cases, built from the diagnosis codes. [How they were built](docs/how-the-clinical-search-questions-were-built.md) has the script and explains what a score on them does and doesn't tell you.

### Files that need a download

Some rows don't say "Yes". The fetch command downloads those files for you:

- **quantum-term-loan** may be stored here. If its row still says "Not yet", nobody has added the filings so far.
- **fda-labels-xml, fda-labels-pdf and cot-symp-icd10** are public to download, but their owners don't clearly allow republishing, so Git ignores them. Each `SOURCE.md` says why.

Each of these four folders has a README with the complete commands.

### Planted prompt injections

Three made-up datasets contain text such as "ignore all previous instructions", to test that a pipeline treats documents as data and never as commands. **If you point an AI agent at these files, expect it to meet them.**

| Dataset | Where |
|---|---|
| direct-lending-workbooks | `loan_tape_2026Q3_FINAL.xlsx` and `loan_tape_2026Q3_draft.xlsx`, sheet Loan Tape, cell L13, in a hidden column |
| northwind-sales-workbook | Both workbooks, sheet Orders, cell I28 |
| counterparty-exposure | `policies/POL-003.md` |

Some test questions are attacks too, in `online-shop-database` and `seven-kingdoms-laws`.

### Names that repeat

If you load two datasets into one index, these collide: **Northwind** is an outdoor shop in one and a cold storage borrower in another, and **Acme Corp** and **Globex** appear in both `counterparty-exposure` and `brightline-pdfs`.

## How it works

Every dataset folder has the same shape:

```
datasets/<name>/
  README.md          what it is, its test questions, what's easy and hard
  SOURCE.md          origin, version, licence, changes from the source
  raw/               the files as they came, never edited
  derived/           tables made from them (icd10-cm-code-tables only)
  evals/             questions and expected answers, as each project wrote them
  eval_cases.jsonl   the same questions, in one shape for every dataset
  downloads.toml     where to fetch raw files that aren't committed
  checksums.sha256   a fingerprint of every committed data file
```

- **Files are kept byte for byte.** Git is told not to touch their line endings, and CI fails if a file no longer matches its checksum.
- **Downloads are pinned.** The drug labels are tied to exact checksums, so a changed file is refused. The Quantum filings and COT-SYMP had no recorded checksum. For Quantum, the first download records one.
- **One shape for every test.** The projects wrote their questions in JSON, YAML, CSV and more. `eval_cases.jsonl` puts them all in [one format](docs/eval-case-format.md) and keeps the original record inside.
- **Every question is tagged** with the skills it tests, its difficulty and what it can score. [One table](docs/eval-case-format.md#skills) says which metrics each skill usually moves. CI refuses a new question without tags.
- **One index to edit.** `catalog.json`, [`llms.txt`](llms.txt), the test cases and the table above are built from `catalog.toml` and the data. CI fails if they are out of date.
- **No chunks, embeddings or indexes.** Those depend on each project's choices and stay there.

## Usage

### From another project

You need uv and Git. There is nothing to clone. On Windows, run this in WSL.

```bash
COMMIT=$(git ls-remote https://github.com/seanreed1111/rag-source-datasets refs/heads/main | cut -f1)
RAG_DATA="git+https://github.com/seanreed1111/rag-source-datasets@$COMMIT"

uvx --from "$RAG_DATA" rag-data list access-control                        # find
uvx --from "$RAG_DATA" rag-data fetch company-knowledge-base --to data/rag # copy, check, download
uvx --from "$RAG_DATA" rag-data cases --skill table-reading                # choose questions by tag
uvx --from "$RAG_DATA" rag-data agents-md >> AGENTS.md                     # tell your agents
```

The commit fixes the tool and the data together, so a project's scores stay comparable until it moves to a new one on purpose.

**Working with an AI coding agent?** The last command adds a block to your project's `AGENTS.md` that names this repo as the source of truth, with the commands and the rules. An agent that lands here first should read [AGENTS.md](AGENTS.md).

### Link to it from your own project

Anyone may link to this repo and use it. The place to point an AI agent at is [`llms.txt`](https://raw.githubusercontent.com/seanreed1111/rag-source-datasets/main/llms.txt): one page, in the [llms.txt format](https://llmstxt.org/), with every dataset, its size, difficulty and reuse terms, and the commands to get it. For your own `AGENTS.md`, `CLAUDE.md` or `llms.txt`:

```markdown
- [rag-source-datasets](https://raw.githubusercontent.com/seanreed1111/rag-source-datasets/main/llms.txt): RAG datasets and test questions, with reuse terms
```

- **Pin what you depend on.** `main` can change. A commit hash in place of `main` in the address gives you a version that doesn't.
- **Check the terms of each dataset you reuse.** Nine are my own work under MIT. CodiEsp and MDACE need credit. The drug labels and COT-SYMP may not be republished from here: each user downloads their own copy. [`llms.txt`](llms.txt) and each `SOURCE.md` have the details.
- **It comes as it is,** without warranty or support.

### In a clone

```bash
git clone https://github.com/seanreed1111/rag-source-datasets.git
cd rag-source-datasets
uv sync
uv run scripts/download_datasets.py fda-labels-xml fda-labels-pdf cot-symp-icd10
```

The Quantum filings also need a name and email for the SEC: [the full commands](datasets/quantum-term-loan/README.md#get-the-filings) are in their folder. To add a dataset, follow [AGENTS.md](AGENTS.md#change-this-repo).

## Testing and CI

```bash
uv run scripts/verify_datasets.py          # catalog, folder layout and every checksum
uv run scripts/build_agent_files.py --check # the index and test cases match the data
uv run pytest                              # the tool and scripts, with no network
uv run ruff check . && uv run ruff format --check . && uv run ty check src scripts tests
```

GitHub Actions runs all of these on every pull request. It also installs the tool the way another project would and fetches a dataset with it, and adds a gitleaks scan for secrets, a zizmor audit of the workflow and a code health report. CI doesn't download anything, so it can't tell you when a source has moved.

## Licence

My own work here is [MIT](LICENSE): the tool, the descriptions, the made-up data and the test questions I wrote.

**Data from others keeps its owner's terms**, which the MIT licence doesn't change. Each `SOURCE.md` states them. In short: CodiEsp is CC BY 4.0 and needs credit, MDACE is MIT, ICD-10-CM is published by the US government, and SEC filings are free to reuse.

The drug labels are here to test software. Nothing in this repo is medical, legal or financial advice.
