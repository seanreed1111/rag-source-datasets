# Company knowledge base

Time off, expenses, remote work, security, an incident runbook, product FAQ, pricing and confidential salary bands. The point is access control, not search. About 830 words.

**Kind:** made up. **Difficulty:** easy. **Licence:** MIT.

## Files

Eight Markdown files. The `access` field on top says who may read each one: four internal, two public, one engineering, one HR.

## Test questions

**To load them, use [`eval_cases.jsonl`](eval_cases.jsonl):** every case in [one shape](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/eval-case-format.md). It is built from these originals:

- `evals/questions.json`: 13 questions, asked by different kinds of user

### Who may read what

| User | Access levels |
|---|---|
| `anon` | public |
| `alice` | public, internal |
| `bob` | public, internal, hr |
| `cara` | public, internal, hr, engineering |

## What's easy

- One topic per file, plain wording, one clear answer per question.

## What's hard

- **Refusals must not leak.** The system can't hint that a salary document exists.
- **Chunks need their title.** "Up to 5 days carry over" is meaningless alone.
- **Users say it differently.** "Money back for a work trip" has to find "reimbursement".

## Used in

- [learn-langgraph](https://github.com/seanreed1111/learn-langgraph)
