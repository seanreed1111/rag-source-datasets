"""Collect a dataset's eval cases, add their tags, and refuse any case that lacks something.

Cases come from two places:

    evals/cases.jsonl   new questions, tags included, in the shape of docs/eval-case-format.md
    eval_adapters.py    files that older projects wrote in their own formats. Their tags are in
                        eval_tags.toml, so the original files stay as they are
"""

from __future__ import annotations

import json
import tomllib
from collections import Counter
from collections.abc import Collection, Iterator
from pathlib import Path

from eval_adapters import ADAPTERS, Difficulty, EvalCase, Outcome
from rag_source_datasets.catalog import load_downloads

NEW_CASES_FILE = "evals/cases.jsonl"
TAGS_FILE = "eval_tags.toml"
EVERY_CASE = "*"
HOW_TO = "How to choose tags, with an example: docs/eval-case-format.md#tag-a-question"


class CaseProblemsError(ValueError):
    def __init__(self, problems: list[str]) -> None:
        listed = "\n".join(f"- {problem}" for problem in problems)
        super().__init__(f"{len(problems)} problem(s) in the eval cases:\n{listed}\n{HOW_TO}")


def _new_cases(folder: Path) -> Iterator[EvalCase]:
    """Raises ValueError, whose text says what to change."""
    path = folder / NEW_CASES_FILE
    if not path.is_file():
        return
    for number, line in enumerate(path.read_text("utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        record = json.loads(line)
        if not (record.get("id") and record.get("case_set")):
            raise ValueError(f'{NEW_CASES_FILE}, line {number}: give it an "id" and a "case_set"')
        case_id = f"{folder.name}/{record['case_set']}/{record['id']}"
        record |= {"id": case_id, "dataset": folder.name, "source_file": NEW_CASES_FILE}
        yield EvalCase.model_validate(record)


def _older_cases(folder: Path) -> tuple[list[EvalCase], list[str]]:
    """Cases from the adapters with their tags, and tags that belong to no case."""
    if folder.name not in ADAPTERS:
        return [], []
    path = folder / TAGS_FILE
    tags = tomllib.loads(path.read_text("utf-8")) if path.is_file() else {}
    cases = []
    for case in ADAPTERS[folder.name](folder):
        found = tags.get(_key(case), tags.get(EVERY_CASE, {}))
        cases.append(EvalCase.model_validate({**case.model_dump(), **found}))
    unused = tags.keys() - {_key(case) for case in cases} - {EVERY_CASE}
    return cases, [
        f"{folder.name}/{TAGS_FILE}: no case is called {key!r}" for key in sorted(unused)
    ]


def _key(case: EvalCase) -> str:
    return case.id.removeprefix(f"{case.dataset}/")


def _where(case: EvalCase) -> str:
    if case.source_file == NEW_CASES_FILE:
        return (
            f'add "skills" and "difficulty" to its line in datasets/{case.dataset}/{NEW_CASES_FILE}'
        )
    return (
        f"in datasets/{case.dataset}/{TAGS_FILE}, add: "
        f'"{_key(case)}" = {{ difficulty = "medium", skills = ["lookup"] }}'
    )


def _missing_files(case: EvalCase, folder: Path) -> list[str]:
    """Named sources that are neither here nor downloadable. The part after # is not checked."""
    downloadable = {entry.path for entry in load_downloads(folder)}
    paths = [source.split("#")[0] for source in case.expected_sources + case.must_not_cite]
    return [path for path in paths if path not in downloadable and not (folder / path).is_file()]


def problems_in(case: EvalCase, skills: Collection[str], folder: Path) -> Iterator[str]:
    if not case.skills or case.difficulty is None:
        yield (
            f"{case.id} has no {'skills' if not case.skills else 'difficulty'}. Read the question, "
            f"then {_where(case)}. Skills: {', '.join(skills)}. "
            f"Difficulty: {', '.join(Difficulty)}."
        )
    for unknown in [skill for skill in case.skills if skill not in skills]:
        yield (
            f"{case.id} has an unknown skill, {unknown!r}. Use one of: {', '.join(skills)}. If "
            "none fits, propose a new one: add it to skills.toml in the same pull request, and "
            "ask for it in the description."
        )
    if case.expected_outcomes == [Outcome.ANSWER] and case.gold_data() == ["outcome"]:
        yield (
            f"{case.id} expects an answer but has nothing to check it with. Add at least one of: "
            "expected_answer, expected_sources, expected_quote, must_contain."
        )

    if missing := _missing_files(case, folder):
        yield f"{case.id} names files that do not exist in this dataset: {', '.join(missing)}"


def load_cases(folder: Path, skills: Collection[str]) -> tuple[list[EvalCase], list[str]]:
    """Every case of one dataset, ready to write, and what is wrong with them."""
    try:
        cases, problems = _older_cases(folder)
        cases += _new_cases(folder)
    except ValueError as exc:
        return [], [f"{folder.name}: a case does not have the right shape: {exc}"]
    problems += [problem for case in cases for problem in problems_in(case, skills, folder)]
    twice = [name for name, times in Counter(case.id for case in cases).items() if times > 1]
    problems += [f"{name}: this id is used twice" for name in twice]
    return [case.model_copy(update={"gold": case.gold_data()}) for case in cases], problems
