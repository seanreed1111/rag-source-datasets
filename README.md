# rag-source-datasets

The source documents, tables and test questions behind my retrieval-augmented generation (RAG) projects, in one place, for anyone who wants realistic data to build or test one.

## Why this exists

A RAG system answers questions from a set of documents instead of from what an AI model happens to remember. How well it works depends mostly on those documents, and a tidy sample hides the problems that matter: contracts where the old and new terms sit side by side, spreadsheets where a hidden note changes the answer, near-identical drug labels where a mix-up could hurt someone.

While building RAG projects I collected or wrote data with those problems, and it ended up scattered across nine repositories. This one brings it together. Each dataset says what it is, where it came from, who owns it, and what makes it easy or hard. Most come with test questions, so a new project can measure itself from its first day.

## Tech stack at a glance

This is mostly data. Two small scripts keep it honest.

| Technology | Version | Why it was chosen |
|---|---|---|
| Python | 3.13 or newer | The language of the projects that use this data |
| uv | 0.11 or newer | One tool for Python, packages and the lock file |
| httpx2 | 2.18.1 | Async HTTP client for the download script |
| Pydantic, pydantic-settings | 2.14.4, 2.16.4 | Check the catalog's shape; read settings and command-line options |
| pytest, Ruff, ty | 9.2.0, 0.17.8, 1.5.0 | Tests, lint and format, type checks |
| GitHub Actions, gitleaks, zizmor | 8.30.1, 1.33.1 (the last two) | Check every file's checksum, scan for secrets, audit the workflow itself |
| beads (`bd`) | 1.4.2 | Tracks open work inside the repo |

## The datasets

| Dataset | What it is | Difficulty | Raw files here? |
|---|---|---|---|
| [quantum-term-loan](datasets/quantum-term-loan/) | The 2021 loan agreement and its 18 later amendments, waiver and agency documents | Hard | Not yet: download first |
| [fda-labels-xml](datasets/fda-labels-xml/) | The official prescribing information for 50 top-selling drugs, with section codes | Medium to hard | No: terms unclear |
| [fda-labels-pdf](datasets/fda-labels-pdf/) | The PDF version of the drug labels, as first used in February 2026 | Hard | No: terms unclear |
| [icd10-cm-code-tables](datasets/icd10-cm-code-tables/) | All 74,719 billable US diagnosis codes, their hierarchy and the index | Medium | Yes |
| [codiesp-clinical-cases](datasets/codiesp-clinical-cases/) | 1,000 published clinical cases in Spanish and English, coded by professionals | Hard | Yes |
| [cot-symp-icd10](datasets/cot-symp-icd10/) | 12,132 generated questions that ask for the ICD-10 code of a condition | Easy | No: terms unclear |
| [mdace-code-evidence](datasets/mdace-code-evidence/) | Which characters of 354 hospital charts justify each billing code, without the charts | Hard | Yes |
| [direct-lending-workbooks](datasets/direct-lending-workbooks/) | Loan lists, borrower financials and covenant tests of a fictional credit fund | Hard | Yes |
| [northwind-sales-workbook](datasets/northwind-sales-workbook/) | A year of orders, returns and account notes of a fictional outdoor shop | Medium | Yes |
| [counterparty-exposure](datasets/counterparty-exposure/) | Who owes a fictional credit desk how much, who may see it, and three policies | Medium | Yes |
| [online-shop-database](datasets/online-shop-database/) | Customers, products and orders for an agent that writes SQL | Easy | Yes |
| [brightline-pdfs](datasets/brightline-pdfs/) | Four short PDFs from a fictional data services company | Easy | Yes |
| [seven-kingdoms-laws](datasets/seven-kingdoms-laws/) | A linked legal code for a fantasy realm, with two restricted files | Medium | Yes |
| [company-knowledge-base](datasets/company-knowledge-base/) | Eight one-page internal documents of a fictional software company | Easy | Yes |
| [research-blog-summaries](datasets/research-blog-summaries/) | Three short summaries of AI research topics, for a first RAG lesson | Easy | Yes |

Difficulty is my judgment of how hard it is to retrieve correct answers, not a measured score. [`catalog.toml`](catalog.toml) holds the same index for code to read, with licences and the projects that use each dataset.

### Not in the repo yet

- **quantum-term-loan:** the 19 filings can be published here, but nobody has downloaded them into the repo yet.
- **fda-labels-xml, fda-labels-pdf, cot-symp-icd10:** public to download, but their owners don't clearly allow republishing. Git ignores these files. Each `SOURCE.md` says why.

One script downloads any of them. See [Usage](#usage).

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
  evals/             questions and expected answers, if there are any
  downloads.toml     where to fetch raw files that aren't committed
  checksums.sha256   a fingerprint of every committed data file
```

- **Files are kept byte for byte.** Git is told not to touch their line endings, and CI fails if a file no longer matches its checksum.
- **Downloads are pinned.** The drug labels are tied to exact checksums, so a changed file is refused. The Quantum filings and COT-SYMP had no recorded checksum. For Quantum, the first download records one.
- **No chunks, embeddings or indexes.** Those depend on each project's choices and stay there.

## Usage

On Windows, run these in WSL.

```bash
git clone https://github.com/seanreed1111/rag-source-datasets.git
cd rag-source-datasets
uv sync
```

Point your project at a folder, or read the catalog:

```python
import tomllib
from pathlib import Path

repo = Path("rag-source-datasets")
catalog = tomllib.loads((repo / "catalog.toml").read_text())
for name, dataset in catalog["datasets"].items():
    print(name, dataset["difficulty"], dataset["license"])
```

To keep a project's scores comparable over time, use a fixed commit of this repo.

### Download what isn't here

```bash
uv run scripts/download_datasets.py fda-labels-xml fda-labels-pdf cot-symp-icd10
```

The Quantum filings come from the SEC, which asks automated clients for a contact:

```bash
cp .env.example .env      # then put your name and email in it
uv run scripts/download_datasets.py quantum-term-loan
```

A run can be repeated: files that are already there are skipped.

### Add a dataset

1. Create `datasets/<name>/` with a `README.md`, a `SOURCE.md` and the files in `raw/`.
2. Check that its licence allows republishing. If that isn't clear, write a `downloads.toml` instead of committing the files.
3. Add it to `catalog.toml` and to the table above.
4. Record its checksums: `uv run scripts/verify_datasets.py --update`.

## Testing and CI

```bash
uv run scripts/verify_datasets.py   # catalog, folder layout and every checksum
uv run pytest                       # the scripts, with no network
uv run ruff check . && uv run ruff format --check . && uv run ty check scripts tests
```

GitHub Actions runs all of these on every pull request, plus a gitleaks scan for secrets, a zizmor audit of the workflow and a code health report. CI doesn't download anything, so it can't tell you when a source has moved.

## Licence

My own work here is [MIT](LICENSE): the scripts, the descriptions, the made-up data and the test questions I wrote.

**Data from others keeps its owner's terms**, which the MIT licence doesn't change. Each `SOURCE.md` states them. In short: CodiEsp is CC BY 4.0 and needs credit, MDACE is MIT, ICD-10-CM is published by the US government, and SEC filings are free to reuse.

The drug labels are here to test software. Nothing in this repo is medical, legal or financial advice.
