# FDA drug labels, 50 drugs, PDF

50 prescribing information PDFs, 3,713 pages and 81 MB. The same kind of label as [fda-labels-xml](../fda-labels-xml/), without the section codes: this is the hard version of the same problem.

**Kind:** real. **Difficulty:** hard. **Licence:** Unclear: written by the manufacturers, many marked all rights reserved.

## Files

**Not in the repo**, because the reuse terms are unclear (see [SOURCE.md](SOURCE.md)). Run `uv run scripts/download_datasets.py fda-labels-pdf`. It fetches the exact files from the Git history of rag-drug-prescribing-info and checks each SHA-256.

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
