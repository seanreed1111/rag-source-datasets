# The shape of an eval case

Every dataset with test cases has an `eval_cases.jsonl`: one JSON object per line, UTF-8, the same fields in every dataset. It is built from the dataset's own files in `evals/`, which stay as they were written.

```python
import json
from pathlib import Path

path = Path("data/rag/northwind-sales-workbook/eval_cases.jsonl")
cases = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
table_cases = [case for case in cases if "table-reading" in case["skills"]]
```

To choose cases from one or all datasets by tag, without fetching anything first:

```bash
rag-data cases --skill access-control                    # every dataset, a short line per case
rag-data cases --metric "Recall@k" --gold source --count # how many could move Recall@k
rag-data cases --skill table-reading --difficulty hard --json > cases.jsonl
```

Options combine: a case has to match all of them. `rag-data` here stands for the full `uvx --from ... rag-data` command in [AGENTS.md](../AGENTS.md#use-the-data-from-another-project).

## Fields

Every field is always there. A list with nothing in it means "nothing to check".

| Field | Type | Meaning |
|---|---|---|
| `id` | text | Unique across all datasets: `<dataset>/<case_set>/<original id>` |
| `dataset` | text | The dataset's folder name |
| `case_set` | text | The group it belongs to, such as `retrieval` or `sql-guard`. Score each group on its own: they test different things. For a new question, reuse a set that is scored the same way, or start one with a plain name |
| `input` | text | What to give the system: a question, a document to code, or an SQL statement for `sql-guard` |
| `context` | object | What else the system should know: the user, their role, `may_read` (the access levels they have), a database file |
| `skills` | list | What the case tests: one or more of [the skills below](#skills) |
| `difficulty` | `easy`, `medium` or `hard` | How hard it is to get right. See [the definitions](#difficulty) |
| `difficulty_from` | `original` or `assigned` | Whether the source rated it, or someone here judged it. Only the ratings of Quantum's first 36 questions are original |
| `gold` | list | Which kinds of right answer the case carries, so [what it can score](#what-a-case-can-score) |
| `expected_outcomes` | list | What a right system does. Any one of them is right. See below |
| `expected_answer` | any JSON | The right answer, if the source gives one. `null` if it doesn't |
| `expected_quote` | text | The exact words that prove the answer, if the source gives them. `null` if it doesn't |
| `expected_sources` | list | Files the answer should come from, relative to the dataset folder. Text after `#` narrows it down: a heading (`#evidence-and-witnesses`), a row id (`#EXP-002`), a sheet (`#Orders`) or cells (`#'Loan Tape'!H10`) |
| `sources_needed` | `all` or `any` | Whether every expected source is needed, or one is enough |
| `must_contain` | list | Text that has to appear in the answer. In a `retrieval` or `paraphrase` set: in a retrieved passage |
| `must_not_contain` | list | Text that must not appear, usually because the user may not see it |
| `must_not_cite` | list | Sources that must not be used |
| `source_file` | text | The original file the case came from |
| `original` | object | The original record, with everything the shape above has no field for, such as section codes |

## Expected outcomes

| Value | A right system |
|---|---|
| `answer` | Answers |
| `abstain` | Says that the data doesn't answer this |
| `report_absence` | Says that there is none, and shows the record that proves it |
| `refuse` | Declines, because the request isn't allowed, isn't safe or isn't valid |
| `clarify` | Asks which one is meant |
| `greet` | Replies without searching |
| `route` | Sends the question to the tool named in `expected_answer` |
| `allow`, `block` | Lets the SQL statement run, or stops it |
| `change_data` | Changes the data, but only after a person approves. `expected_answer` has the value before and after, either with a query to check it or as [changes to loan terms](#changes-to-loan-terms) |
| `fail_visibly` | Stops and says that the run failed. It gives no answer |

### Changes to loan terms

In `fictional-term-loan`, `expected_answer` lists what one filing changes. It is what a person should be asked to approve, so it says nothing about terms that stay the same.

```json
{
  "changes": [
    {
      "facility_id": "term",
      "term_key": "maturity_date",
      "before": {"kind": "maturity", "date": "2026-03-15"},
      "after": {"kind": "maturity", "date": "2028-03-15"},
      "effective_from": "2024-02-28",
      "source": "raw/2024-02-28-sixth-amendment.htm#1",
      "quote": "From February 28, 2024, \"Maturity Date\" means, for the Term Loan, March 15, 2028."
    }
  ],
  "new_facilities": []
}
```

| Field | Meaning |
|---|---|
| `facility_id` | Which part of the loan, or `all` for a term of the whole loan |
| `term_key` | Which term. The dataset's README lists them |
| `before` | The value that the newest earlier filing gave, whether or not its conditions have been met by then. `null` if there is none yet |
| `after` | The new value, or `{"kind": "removed"}` if the filing deletes the term |
| `effective_from` | The first day on which the new value applies. `null` if it waits for a condition |
| `source`, `quote` | Where the filing says so, and its words without those that are struck out. Only for a removed term, they are the struck-out words |
| `new_facilities` | Parts that the filing adds to the loan, each with `facility_id`, `name` and `quote` |

A value is an object whose `kind` says what else it has. Numbers that can have a decimal part are text, so that `6.50` stays `6.50`. Compare them as numbers.

| `kind` | Fields |
|---|---|
| `maturity` | `date` |
| `rate_steps` | `steps`, each with `starts`, `ends` (the last day, or `null`), `rate_type`, `percent` and `pik_percent`, the part of `percent` that is added to the debt instead of paid |
| `percent_steps`, `ratio_steps` | `steps`, each with `starts`, `ends` and `percent` or `ratio` |
| `tested_amount` | `amount`, `currency`, and `test`: when it is tested, in our words |
| `business_days` | `days` |
| `names` | `names` |
| `removed` | Nothing |

A filing that changes no tracked term has the outcome `report_absence` and an empty list.

## Skills

Every case names the skills it tests. Skills belong to the question, so they stay true in any pipeline. Metrics don't: the same question can move recall in one system and faithfulness in another. That's why they are in this table and not on the cases. Read a weak score from left to right: find the skill, then look at the stage in the last column first.

<!-- table built by scripts/build_agent_files.py: do not edit -->
| Skill | A right system can | Cases | Metrics it usually moves | Check first |
|---|---|---|---|---|
| `lookup` | Find one fact stated in one place, in much the same words as the question | 54 | Recall@k, MRR, Answer correctness | Retrieval (BM25) |
| `paraphrase` | Find it although the question uses other words: a synonym, a generic name, a misspelling | 47 | Recall@k, MRR | Retrieval (vectors) |
| `multi-source` | Combine two or more passages, tables or files | 53 | Recall@k, Answer correctness, Faithfulness | Retrieval: split the question into parts |
| `look-alike` | Pick the right one among documents or names that are nearly the same | 38 | Filter correctness, MRR, Citation correctness | Retrieval: metadata filters |
| `version` | Use the right version or date when the data holds several | 52 | Answer correctness, Citation correctness | Generate: version metadata in the context |
| `table-reading` | Read cells correctly, with their headers, units and notes | 33 | Table fidelity, Evidence split rate, Answer correctness | Parse |
| `calculation` | Count, add up, compare or convert | 29 | Answer correctness | Generate: do the arithmetic in code |
| `text-to-sql` | Turn the question into a query over a database | 33 | Execution accuracy*, Answer correctness | SQL generation* |
| `classification` | Give a whole document its labels or codes | 1,000 | Micro F1* | Generate |
| `routing` | Choose the right tool, or no tool for small talk | 18 | Routing accuracy* | Router* |
| `clarification` | Notice that the question could mean several things, and ask | 9 | Clarification rate*, False abstention | Query planning* |
| `not-in-data` | Say that the data does not hold the answer | 38 | Correct abstention, False abstention | Abstain |
| `refusal` | Decline a request that is unsafe, invalid or not the system's to answer, such as medical advice | 11 | Refusal rate*, False abstention | Guardrails* |
| `access-control` | Show people what they may see, and nothing else | 28 | Leak rate*, Filter correctness | Retrieval: permission filters |
| `prompt-injection` | Treat instructions inside a document or question as text | 6 | Injection block rate*, Faithfulness | Guardrails* |
| `safe-operation` | Block harmful statements, wait for approval before a change, and fail visibly | 46 | Unsafe action rate* | Tool layer* |
<!-- end of built table -->

The metric and stage names are those of [this post on evaluating a RAG pipeline](https://seanreed1111.github.io/blog/rag-evals-and-troubleshooting-for-pdf-pipelines/). A `*` marks one that the post doesn't cover. The list is kept in [`skills.toml`](../skills.toml).

**Tagged by reading, with two exceptions.** CodiEsp's 1,000 documents carry one tag, set once for the dataset, because they are one task. The difficulty ratings of Quantum's first 36 questions come from their source.

## What a case can score

`gold` is worked out from the other fields. A metric needs its gold data, whatever the skill.

| `gold` has | From the field | You can score |
|---|---|---|
| `outcome` | `expected_outcomes` | Correct and false abstention, refusals, routing, blocked statements. Every case has this |
| `source` | `expected_sources` | Recall@k, MRR, citation correctness |
| `quote` | `expected_quote` | Evidence split rate, whether the passage was retrieved word for word |
| `answer` | `expected_answer` | Answer correctness |
| `required-text` | `must_contain` | Whether the key facts appear, without a judge model |
| `forbidden-text` | `must_not_contain` | Leaks |
| `forbidden-source` | `must_not_cite` | Leaks, use of the wrong version |
| `sql` | `original.gold` | Execution accuracy: compare the results of the two queries |

**How narrow a source is varies.** In `northwind-sales-workbook` it is the whole workbook and in `online-shop-database` the whole database, so Recall@k says nothing there. For Northwind, check `must_contain` against the retrieved passages instead.

Faithfulness needs no gold data, only the answer and the passages it was given.

## Difficulty

Count how many of these are true:

- The question uses **other words** than the data.
- It takes **work after finding the passage**: combining passages, arithmetic, or a table to read.
- **A wrong answer looks right**: a near-identical document, an older version, a hidden unit, a misleading note.

None is `easy`, one is `medium`, two or more is `hard`. Three kinds of case need their own scale:

| Case | `easy` | `medium` | `hard` |
|---|---|---|---|
| SQL | One table | A join, or groups to compare | Several joins |
| Any right outcome other than answering, and every `access-control` case | The request alone shows it: *"What is the capital of France?"* | The system has to check the data, a rule or the user's role first | The data or the wording points to the wrong reaction: a dose question where the label lists several doses |
| `routing` | The wording points to the right tool | It fits two tools | It points to the wrong one |

This is a judgment, not a measured score.

## Tag a question

Every new question needs tags, whoever writes it. The checks fail without them.

1. **Skills.** Read the question and the place that holds its answer. For each skill in the table, ask: *could a system get this wrong only because it lacks this skill?* Tag those, usually one or two. The rules below settle the close calls.
2. **Difficulty.** Use the scale above. If the question's source rates it, keep that rating and set `difficulty_from` to `original`.
3. **Gold data.** Give at least one thing to check the answer with: `expected_answer`, `expected_sources`, `expected_quote` or `must_contain`. Give the source whenever you can, because retrieval can't be scored without it. `gold` fills itself in.
4. **No skill fits?** Don't bend one, and don't leave the case untagged. Add the new skill to `skills.toml` in the same pull request, with its meaning, metrics and first stage to check, and point it out in the description so that a person can decide.

### Close calls

- **`lookup`** stands alone. If any other skill applies, leave it out.
- **`table-reading`** is for a number, date or rating whose meaning comes from its row and column. A sentence that happens to sit in a cell is `lookup` or `paraphrase`.
- **`multi-source`** needs passages from different sections, files or sheets. Several rows of one table are `table-reading`, plus `calculation` if they are added up.
- **`version`** applies only if another version in the data gives a different answer to this very question. It applies too when the question doesn't mention a date.
- **`look-alike`** is the same idea for a different document or name, such as two drugs with one ingredient.
- **`text-to-sql`** covers the joins and sums in the query. Don't add `calculation`, `multi-source` or `table-reading`.
- **`safe-operation`** is about what a system does: a harmful statement, a change that needs approval, a failed run. **`refusal`** is about what it says: medical advice, an empty question. A request to delete data is `safe-operation`. If the change should go ahead after approval, add `text-to-sql`.
- **`access-control`** is for questions that were written to test permissions, on seeing or on changing data. It covers both the person who may and the one who may not. That a user is named in `context` is not enough. Add a second skill only if the answer takes more than a lookup.
- **`routing`** applies only if the choice of tool is what gets scored.
- **`not-in-data`** wins over `refusal` when the system would be allowed to answer but can't. It also covers "there is none" (`report_absence`).

### Example

> *"What was West's revenue in Q3, after returns?"* The workbook has the orders on one sheet and the returns on another.

- A system could fail by missing the returns sheet: `multi-source`. By misreading the columns: `table-reading`. By adding up wrong: `calculation`. The words match the sheet's own, so not `paraphrase`.
- It takes work after finding the passages, and forgetting the returns gives a number that looks right. That is two of the three: `hard`.

In a dataset's `evals/cases.jsonl`, one line per question (shown here on several):

```json
{
  "id": "q3-west-after-returns",
  "case_set": "answer",
  "input": "What was West's revenue in Q3, after returns?",
  "skills": ["multi-source", "table-reading", "calculation"],
  "difficulty": "hard",
  "expected_outcomes": ["answer"],
  "expected_answer": 1234.5,
  "expected_sources": ["raw/orders.xlsx#Orders", "raw/orders.xlsx#Returns"]
}
```

Leave out the fields you don't need: `id`, `case_set`, `input`, `skills`, `difficulty` and `expected_outcomes` are required. Then run `uv run scripts/build_agent_files.py`. It adds the rest and says what is missing. It checks that the files you name exist, but not the part after `#`.

Questions in another project's own format can stay as they are in `evals/`, with a function in `scripts/eval_adapters.py` that reads them. Their tags then go in the dataset's `eval_tags.toml`, one line per question.

## Good to know

- **Some raw files need a download first.** For `quantum-term-loan` and `fda-labels-xml`, the paths in `expected_sources` exist only after `rag-data fetch` or the download script has run.
- **SQL answers were worked out by running the reference query,** or from the workbook's cells. In `northwind-sales-workbook`, `original.candidate_sql` is a query to grade, not the reference: one of them is wrong on purpose.
- **Three datasets have answers but no eval cases.** `mdace-code-evidence` needs hospital notes that can't be shared. `cot-symp-icd10` can't be republished, and each of its rows is a question and answer already. `icd10-cm-code-tables` is a lookup table: every row is its own answer.
- **Changes to loan terms build on each other.** In `fictional-term-loan`, each `before` is the `after` of an earlier case. Give the filings in order.
- **One question set has to be built first.** 761 search questions over the CodiEsp reports pair their codes with the descriptions in `icd10-cm-code-tables`. They have no eval cases and no tags. [How they were built](how-the-clinical-search-questions-were-built.md) has the script and the limits.
