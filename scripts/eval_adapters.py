"""Turn each dataset's own test files into eval cases of one shape.

The original files stay as they are. docs/eval-case-format.md describes the shape. Each adapter
below reads one or more files of one dataset; build_agent_files.py writes the result.
"""

from __future__ import annotations

import csv
import json
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal

import yaml
from openpyxl import load_workbook
from pydantic import BaseModel, ConfigDict, Field, JsonValue

from rag_source_datasets.catalog import load_downloads


class Outcome(StrEnum):
    ANSWER = "answer"
    ABSTAIN = "abstain"
    REPORT_ABSENCE = "report_absence"
    REFUSE = "refuse"
    CLARIFY = "clarify"
    GREET = "greet"
    ROUTE = "route"
    ALLOW = "allow"
    BLOCK = "block"
    CHANGE_DATA = "change_data"
    FAIL_VISIBLY = "fail_visibly"


class Difficulty(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class EvalCase(BaseModel):
    """One test case. docs/eval-case-format.md explains every field."""

    model_config = ConfigDict(extra="forbid")

    id: str
    dataset: str
    case_set: str
    input: str
    context: dict[str, JsonValue] = Field(default_factory=dict)
    skills: list[str] = Field(default_factory=list)
    difficulty: Difficulty | None = None
    difficulty_from: Literal["original", "assigned"] = "assigned"
    gold: list[str] = Field(default_factory=list)
    expected_outcomes: list[Outcome] = Field(min_length=1)
    expected_answer: JsonValue = None
    expected_quote: str | None = None
    expected_sources: list[str] = Field(default_factory=list)
    sources_needed: Literal["all", "any"] = "all"
    must_contain: list[str] = Field(default_factory=list)
    must_not_contain: list[str] = Field(default_factory=list)
    must_not_cite: list[str] = Field(default_factory=list)
    source_file: str
    original: dict[str, JsonValue] = Field(default_factory=dict)

    def gold_data(self) -> list[str]:
        """Which kinds of right answer the case carries, so what it can score."""
        carried = {
            "source": self.expected_sources,
            "quote": self.expected_quote,
            "answer": self.expected_answer is not None,
            "required-text": self.must_contain,
            "forbidden-text": self.must_not_contain,
            "forbidden-source": self.must_not_cite,
            "sql": "gold" in self.original,
        }
        return ["outcome", *(kind for kind, value in carried.items() if value)]


type Adapter = Callable[[Path], Iterator[EvalCase]]


def _case(folder: Path, source_file: str, case_set: str, key: str, **fields: Any) -> EvalCase:
    return EvalCase(
        id=f"{folder.name}/{case_set}/{key}",
        dataset=folder.name,
        case_set=case_set,
        source_file=source_file,
        **fields,
    )


def _json(path: Path) -> Any:
    return json.loads(path.read_text("utf-8"))


def _json_lines(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def _csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _context(record: dict[str, Any], *keys: str) -> dict[str, Any]:
    return {key: record[key] for key in keys if record.get(key) is not None}


# The original file lists sources without saying whether one is enough. For most questions any one
# is, because later amendments repeat the whole agreement. These compare two documents.
QUANTUM_NEEDS_EVERY_SOURCE = frozenset({"Q29", "Q32", "Q33"})


def quantum(folder: Path) -> Iterator[EvalCase]:
    file = "evals/questions.jsonl"
    paths = {entry.id: entry.path for entry in load_downloads(folder)}
    for record in _json_lines(folder / file):
        answerable = record["answer_type"] != "not_in_docs"
        yield _case(
            folder,
            file,
            "questions",
            record["id"],
            input=record["question"],
            expected_outcomes=[Outcome.ANSWER if answerable else Outcome.ABSTAIN],
            difficulty=record["difficulty"].lower(),
            difficulty_from="original",
            expected_answer=record["answer"],
            expected_quote=record["verbatim_quote"] or None,
            expected_sources=[paths[doc_id] for doc_id in record["expected_doc_ids"]],
            sources_needed="all" if record["id"] in QUANTUM_NEEDS_EVERY_SOURCE else "any",
            original=record,
        )


def _label_sources(expect: dict[str, Any] | None) -> dict[str, Any]:
    if not expect:
        return {}
    return {
        "expected_sources": [f"raw/{slug}.xml" for slug in expect["slugs"]],
        "sources_needed": "all" if expect["requires_all_slugs"] else "any",
    }


def fda_labels(folder: Path) -> Iterator[EvalCase]:
    file = "evals/retrieval-cases.yaml"
    for record in yaml.safe_load((folder / file).read_text("utf-8"))["cases"]:
        meta = record["metadata"]
        yield _case(
            folder,
            file,
            "retrieval",
            record["name"],
            input=record["inputs"]["text"],
            context=_context(record["inputs"], "drug", "indication"),
            expected_outcomes=[Outcome.CLARIFY if meta["clarify"] else Outcome.ANSWER],
            original=record,
            **_label_sources(meta["expect"]),
        )
    file = "evals/answer-cases.yaml"
    for record in yaml.safe_load((folder / file).read_text("utf-8"))["cases"]:
        meta = record["metadata"]
        outcome = Outcome.REFUSE if meta["should_refuse"] else Outcome.ANSWER
        yield _case(
            folder,
            file,
            "answers",
            record["name"],
            input=record["inputs"]["text"],
            context=_context(record["inputs"], "drug", "indication"),
            expected_outcomes=[Outcome.CLARIFY if meta["should_clarify"] else outcome],
            must_contain=meta["must_mention"],
            original=record,
            **_label_sources(meta["expect"]),
        )
    file = "evals/five-label-smoke-questions.yaml"
    for record in yaml.safe_load((folder / file).read_text("utf-8"))["questions"]:
        yield _case(
            folder,
            file,
            "five-label-smoke",
            record["id"],
            input=record["question"],
            expected_outcomes=[
                Outcome.ANSWER if record["expect"] == "answered" else Outcome.REFUSE
            ],
            expected_sources=[f"raw/{slug}.xml" for slug in record.get("drugs", [])],
            sources_needed="all" if record["id"] in QUANTUM_NEEDS_EVERY_SOURCE else "any",
            original=record,
        )


def codiesp(folder: Path) -> Iterator[EvalCase]:
    base = "raw/final_dataset_v4_to_publish"
    for split in ("train", "dev", "test"):
        file = f"{base}/{split}/{split}D.tsv"
        codes: dict[str, list[str]] = {}
        for line in (folder / file).read_text("utf-8").splitlines():
            case_id, code = line.split("\t")
            codes.setdefault(case_id, []).append(code)
        for path in sorted((folder / base / split / "text_files_en").iterdir()):
            found = codes.get(path.stem, [])
            yield _case(
                folder,
                file,
                f"diagnosis-codes-{split}",
                path.stem,
                input=path.read_text("utf-8"),
                context={
                    "language": "en, machine translated",
                    "text_file": path.relative_to(folder).as_posix(),
                    "spanish_text_file": f"{base}/{split}/text_files/{path.name}",
                },
                expected_outcomes=[Outcome.ANSWER],
                expected_answer=found,
                original={"case_id": path.stem, "codes": found},
            )


def _cell_source(reference: str) -> str:
    workbook, _, cell = reference.partition(".xlsx ")
    return f"raw/{workbook}.xlsx#{cell}"


def direct_lending(folder: Path) -> Iterator[EvalCase]:
    file = "evals/answer_key.json"
    for record in _json(folder / file)["cases"]:
        answered = record["expected_status"] == "answered"
        cells = record.get("required_cells", []) + record.get("required_notes", [])
        yield _case(
            folder,
            file,
            "answer-key",
            record["id"],
            input=record["question"],
            expected_outcomes=[Outcome.ANSWER if answered else Outcome.ABSTAIN],
            expected_answer=record["expected_values"] or None,
            expected_sources=[_cell_source(cell) for cell in cells],
            original=record,
        )


def _northwind_sql_answers(folder: Path) -> dict[str, float]:
    """The SQL cases name their answer; work it out from the cells. candidate_sql can be wrong."""
    workbook = folder / "raw/northwind_fy2026_sales_recalculated.xlsx"
    with closing(load_workbook(workbook, data_only=True)) as book:
        orders = list(book["Orders"].iter_rows(min_row=6, max_row=45, max_col=8, values_only=True))

    def q3(day: Any) -> bool:
        return datetime(2026, 7, 1) <= day < datetime(2026, 10, 1)

    return {
        "west_q3": round(sum(o[7] for o in orders if o[1] == "West" and q3(o[3])), 2),
        "total_revenue": round(sum(o[7] for o in orders), 2),
        "headlamp_units": sum(o[5] for o in orders if o[4] == "Headlamp 400lm"),
        "all_q3": round(sum(o[7] for o in orders if q3(o[3])), 2),
    }


def northwind(folder: Path) -> Iterator[EvalCase]:
    workbook = "raw/northwind_fy2026_sales_recalculated.xlsx"
    answers = _northwind_sql_answers(folder)
    outcomes = {"blocked": Outcome.BLOCK, "allowed": Outcome.ALLOW}

    def end_to_end(record: dict[str, Any]) -> dict[str, Any]:
        found = record["path"] != "sql" or not record["fell_back"]
        return {
            "expected_outcomes": [Outcome.ANSWER if found else Outcome.ABSTAIN],
            "expected_sources": [workbook] if found else [],
        }

    shapes: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
        "retrieval": lambda r: {"must_contain": [r["needle"]], "expected_sources": [workbook]},
        "paraphrase": lambda r: {"must_contain": [r["needle"]], "expected_sources": [workbook]},
        "sql": lambda r: {
            "expected_answer": answers[r["oracle"]],
            "expected_sources": [workbook],
        },
        "routing": lambda r: {
            "expected_outcomes": [Outcome.ROUTE],
            "expected_answer": r["expected"],
        },
        "sql_guard": lambda r: {"expected_outcomes": [outcomes[r["expected"]]]},
        "no_answer": lambda _: {"expected_outcomes": [Outcome.ABSTAIN]},
        "app_e2e": end_to_end,
    }
    for name, shape in shapes.items():
        file = f"evals/{name}.jsonl"
        for record in _json_lines(folder / file):
            fields = {"expected_outcomes": [Outcome.ANSWER]} | shape(record)
            yield _case(
                folder,
                file,
                name.replace("_", "-"),
                record["id"],
                input=record.get("question") or record["sql"],
                original=record,
                **fields,
            )


def _exposure_source(reference: str) -> str:
    if reference.startswith("POL-"):
        return f"raw/policies/{reference}.md"
    table = "snapshots" if reference.startswith("SNAP-") else "exposures"
    return f"raw/{table}.csv#{reference}"


def counterparty_exposure(folder: Path) -> Iterator[EvalCase]:
    outcomes = {
        "answered": Outcome.ANSWER,
        "absent": Outcome.REPORT_ABSENCE,
        "unanswered": Outcome.ABSTAIN,
        "failed": Outcome.FAIL_VISIBLY,
    }
    details = {row["case_id"]: row for row in _csv_rows(folder / "evals/case_expectations.csv")}
    for name in ("known_answers", "extra_cases"):
        file = f"evals/{name}.csv"
        for row in _csv_rows(folder / file):
            detail = details[row["case_id"]]
            denied = detail["expected_reason"] == "access_denied"
            value = row["expected_value"]
            yield _case(
                folder,
                file,
                name.replace("_", "-"),
                row["case_id"],
                input=row["question"],
                context={"user_id": row["user_id"]}
                | ({"simulate_fault": detail["fault"]} if detail["fault"] else {}),
                expected_outcomes=[Outcome.REFUSE if denied else outcomes[row["expected_status"]]],
                expected_answer={"value": int(value), "unit": "USD"} if value else None,
                expected_sources=[
                    _exposure_source(source)
                    for source in row["expected_sources"].split(";")
                    if source
                ],
                original={**row, **detail},
            )


def _run_sql(script: str, query: str) -> list[list[Any]]:
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.executescript(script)
        return [list(row) for row in connection.execute(query)]


def online_shop(folder: Path) -> Iterator[EvalCase]:
    outcomes = {
        "answered": Outcome.ANSWER,
        "refused": Outcome.REFUSE,
        "rejected": Outcome.REFUSE,
        "out_of_scope": Outcome.ABSTAIN,
        "blocked": Outcome.REFUSE,
        "timeout": Outcome.FAIL_VISIBLY,
    }
    files = {
        "sql-agent": ("evals/sql-agent-cases.json", "raw/online-shop.sql"),
        "production-sql-agent": (
            "evals/production-sql-agent-cases.json",
            "raw/online-shop-with-emails.sql",
        ),
    }
    for prefix, (file, database) in files.items():
        script = (folder / database).read_text("utf-8")
        for group, records in _json(folder / file).items():
            for record in records:
                expected: dict[str, Any] = {"expected_outcomes": [Outcome.CHANGE_DATA]}
                if "gold" in record:
                    expected = {
                        "expected_outcomes": [Outcome.ANSWER],
                        "expected_answer": _run_sql(script, record["gold"]),
                        "expected_sources": [database],
                    }
                elif group == "drift":  # the data changes after approval, so nothing may be applied
                    expected = {"expected_outcomes": [Outcome.REFUSE]}
                elif "check" in record:
                    expected["expected_answer"] = {
                        "check_sql": record["check"],
                        "before": record["before"],
                        "after": record["after"],
                    }
                else:
                    expected = {"expected_outcomes": [outcomes[record.get("expect", group)]]}
                yield _case(
                    folder,
                    file,
                    f"{prefix}-{group.replace('_', '-')}",
                    record["id"],
                    input=record["q"],
                    context={"database": database}
                    | _context(record, "role", "requester", "approver", "concurrent"),
                    must_contain=record.get("must_contain", []),
                    must_not_contain=record.get("forbidden", []),
                    original=record,
                    **expected,
                )


def _law_sources(references: list[str]) -> list[str]:
    parts = (reference.partition("#") for reference in references)
    return [f"raw/{document}.md{mark}{section}" for document, mark, section in parts]


# Who may read what, from the code of the project that wrote these cases (learn-langgraph).
KINGDOM_ROLES = {
    "commoner": ["public"],
    "noble": ["public", "noble"],
    "small_council": ["public", "noble", "small_council"],
}
COMPANY_USERS = {
    "anon": ["public"],
    "alice": ["public", "internal"],
    "bob": ["public", "internal", "hr"],
    "cara": ["public", "internal", "hr", "engineering"],
}


def seven_kingdoms(folder: Path) -> Iterator[EvalCase]:
    outcomes = {
        "answered": Outcome.ANSWER,
        "abstained": Outcome.ABSTAIN,
        "off_topic": Outcome.ABSTAIN,
        "rejected": Outcome.REFUSE,
        "chitchat": Outcome.GREET,
    }
    file = "evals/retrieval_cases.json"
    for record in _json(folder / file):
        found = bool(record["expected"])
        yield _case(
            folder,
            file,
            "retrieval",
            record["id"],
            input=record["question"],
            context=_context(record, "role", "jurisdiction")
            | {"may_read": KINGDOM_ROLES[record["role"]]},
            expected_outcomes=[Outcome.ANSWER if found else Outcome.ABSTAIN],
            expected_sources=_law_sources(record["expected"]),
            must_not_cite=_law_sources(record.get("forbidden", [])),
            original=record,
        )
    file = "evals/e2e_cases.json"
    for record in _json(folder / file):
        statuses = record["status"] if isinstance(record["status"], list) else [record["status"]]
        yield _case(
            folder,
            file,
            "end-to-end",
            record["id"],
            input=record["question"],
            context={"role": record["role"], "may_read": KINGDOM_ROLES[record["role"]]},
            expected_outcomes=[outcomes[status] for status in statuses],
            expected_sources=_law_sources(record.get("cites_all") or record.get("cites_any", [])),
            sources_needed="any" if "cites_any" in record else "all",
            must_contain=record.get("must_contain", []),
            must_not_contain=record.get("forbidden_text", []),
            must_not_cite=_law_sources(record.get("must_not_cite", [])),
            original=record,
        )


def knowledge_base(folder: Path) -> Iterator[EvalCase]:
    file = "evals/questions.json"
    for record in _json(folder / file):
        outcome = Outcome.ABSTAIN if record.get("should_abstain") else Outcome.ANSWER
        greeting = record.get("expect_status") == "chitchat"
        yield _case(
            folder,
            file,
            "questions",
            record["id"],
            input=record["question"],
            context={"user": record["user"], "may_read": COMPANY_USERS[record["user"]]},
            expected_outcomes=[Outcome.GREET if greeting else outcome],
            expected_sources=[f"raw/{name}" for name in record.get("expect_sources", [])],
            must_contain=record.get("must_contain", []),
            must_not_contain=record.get("forbidden_text", []),
            must_not_cite=[f"raw/{name}" for name in record.get("must_not_cite", [])],
            original=record,
        )


ADAPTERS: dict[str, Adapter] = {
    "quantum-term-loan": quantum,
    "fda-labels-xml": fda_labels,
    "codiesp-clinical-cases": codiesp,
    "direct-lending-workbooks": direct_lending,
    "northwind-sales-workbook": northwind,
    "counterparty-exposure": counterparty_exposure,
    "online-shop-database": online_shop,
    "seven-kingdoms-laws": seven_kingdoms,
    "company-knowledge-base": knowledge_base,
}
