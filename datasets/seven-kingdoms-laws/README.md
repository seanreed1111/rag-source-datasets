# Laws of the Seven Kingdoms

A fictional legal code for Westeros, the setting of *A Song of Ice and Fire*: crimes, trials, inheritance, marriage, war, debt and regional customs. It stands in for any linked reference work, such as a wiki or runbook. 22 files, about 8,700 words, 181 links between them.

**Kind:** made up. **Difficulty:** medium. **Licence:** MIT for the text; the setting belongs to George R. R. Martin.

## Files

22 Markdown files with metadata on top. 20 are public, one is for nobles only and one is for the small council only. Start with `index.md`.

## Test questions

- `evals/retrieval_cases.json`: 19 questions with the articles that should come back
- `evals/e2e_cases.json`: 16 full questions, including who is asking and one attack

## What's easy

- Clean Markdown, consistent headings, short sections.

## What's hard

- **Answers span articles.** The rule is in one file and its exception is in another.
- **Region changes the answer,** and one file covers nine regions.
- **Public and secret texts conflict,** and links can leak what permissions hide.
- A model may know Westeros from the books and answer from memory.

## Used in

- [learn-langgraph](https://github.com/seanreed1111/learn-langgraph)
