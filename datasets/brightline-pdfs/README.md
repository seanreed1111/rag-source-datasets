# Brightline contracts, policy and invoice

A refund policy, two service agreements with different customers, and an invoice. 9 pages, all with real text.

**Kind:** made up. **Difficulty:** easy. **Licence:** MIT.

## Files

Four PDFs.

## Test questions

None yet.

## What's easy

- Short pages, clear headings, one topic per page.

## What's hard

- **The two contracts are nearly identical.** Only the customer, start year, late fee and notice period differ, so a chunk without its file name is ambiguous.
- **A joined letter trips keyword search.** pypdf 6.17.0 reads "Effective" with a single "ff" character.
- No scans or multi-column pages, so it won't prove that a parser works on real PDFs.

## Used in

- [lunar-harness](https://github.com/seanreed1111/lunar-harness)
