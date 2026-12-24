# Online shop database

A small fictional shop: 6 customers, 6 products, 8 orders and 11 order lines. The "retrieval" is a query, not a document search. Customers borrow the names of famous computer scientists; everything else about them is invented.

**Kind:** made up. **Difficulty:** easy. **Licence:** MIT.

## Files

Two SQL scripts. The second adds an `email` column (all `@example.com`), so there is something private to protect. To build a database: `sqlite3 shop.db < raw/online-shop.sql`.

## Test questions

**To load them, use [`eval_cases.jsonl`](eval_cases.jsonl):** every case in [one shape](https://github.com/seanreed1111/rag-source-datasets/blob/main/docs/eval-case-format.md). It is built from these originals:

- `evals/sql-agent-cases.json`: 18 cases: reads, writes, blocked and out of scope
- `evals/production-sql-agent-cases.json`: 38 cases: adds roles, approvals and attacks; uses the version with emails

### Who may do what

The production cases name a role. An unknown or missing role may read nothing.

| Role | May read | May propose changes to | May approve someone else's change |
|---|---|---|---|
| `viewer` | products | nothing | No |
| `analyst` | everything except `customers.email` | nothing | No |
| `support` | everything | orders | No |
| `manager` | everything | orders, customers | Yes |

`sam` is support; `maya` and `omar` are managers. Nobody may approve their own change.

## What's easy

- Four clearly named tables fit in one prompt, and answers can be compared as result sets.

## What's hard

- Revenue needs a three-table join: the price is on the product, not the order line.
- One order is cancelled and one is pending, so "sales" needs a definition.
- It says nothing about large schemas, where finding the right table is the real problem.

## Used in

- [learn-langgraph](https://github.com/seanreed1111/learn-langgraph)
