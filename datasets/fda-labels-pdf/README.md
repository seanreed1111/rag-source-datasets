# FDA drug labels, 50 drugs, PDF

50 prescribing information PDFs, 3,713 pages and 81 MB. The same kind of label as [fda-labels-xml](../fda-labels-xml/), without the section codes: this is the hard version of the same problem.

**Kind:** real. **Difficulty:** hard. **Licence:** Unclear: written by the manufacturers, many marked all rights reserved.

## Files

`raw/` is empty in this repo. A download puts 50 PDFs (81 MB) there, named by brand. They come from the Git history of rag-drug-prescribing-info, and each one is checked against its SHA-256.

## Get the PDFs

**Never commit these files,** here or in another project. They are free to download, but their owner doesn't clearly allow republishing: see [SOURCE.md](SOURCE.md).

**Into another project,** without cloning this repo:

```bash
COMMIT=$(git ls-remote https://github.com/seanreed1111/rag-source-datasets refs/heads/main | cut -f1)
RAG_DATA="git+https://github.com/seanreed1111/rag-source-datasets@$COMMIT"
uvx --from "$RAG_DATA" rag-data fetch fda-labels-pdf --to data/rag
```

**Into a clone of this repo,** where Git ignores them:

```bash
git clone https://github.com/seanreed1111/rag-source-datasets.git
cd rag-source-datasets
uv sync
uv run scripts/download_datasets.py fda-labels-pdf
git status --short                           # prints nothing: there is nothing to commit
```

## Test questions

None yet.

## What's easy

- Real text, no scans.
- The same drugs as the XML set, so the two can be compared on the same questions.

## What's hard

- **Highlights pages and long tables** come out of plain extraction in the wrong order.
- **Section boundaries have to be guessed** from headings.
- **Different label versions from the XML set.** The PDFs are from February 2026 or earlier, so an answer can differ from the XML and still match its own source.
- **Some files are a sister product.** `darzalex` is Darzalex Faspro, `opdivo` is Opdivo Qvantig and `tecentriq` is Tecentriq Hybreza. `downloads.toml` gives the product named inside each file.

## Used in

- [rag-drug-prescribing-info](https://github.com/seanreed1111/rag-drug-prescribing-info)
