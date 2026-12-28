# ICD-10-CM diagnosis codes, April 2026

The diagnosis codes used on US medical records and claims: 74,719 billable codes in 1,918 categories, 297 sections and 22 chapters. Effective April 1 to September 30, 2026. **The FY2027 release replaced it on October 1, 2026**, so use this for projects and tests, not for coding real claims.

**Kind:** real. **Difficulty:** medium. **Licence:** Published by the US government (CDC/NCHS); ICD-10 itself belongs to the WHO.

## Files

`raw/` holds the official files: the code list and five XML files (tabular list, index, drug table, external cause index, neoplasm table). `derived/` holds five CSV tables made from them, including one with every code joined to its category, section and chapter.

## Test questions

None in the common format. The descriptions do serve as questions elsewhere: 761 of them become searches over the reports in [codiesp-clinical-cases](../codiesp-clinical-cases/). [How those questions were built](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/how-the-clinical-search-questions-were-built.md).

## What's easy

- One short description per code, and a clean four-level hierarchy.
- Exact lookups by code need no search at all.

## What's hard

- **Thousands of near-identical descriptions** that differ by side, encounter or severity.
- **Everyday words differ from the official ones.** "Heart attack" has to find "myocardial infarction". The index XML helps.
- **Codes are written two ways:** `E1165` here, `E11.65` in most clinical text.

## Used in

- [icd10-codes](https://github.com/seanreed1111/icd10-codes)
