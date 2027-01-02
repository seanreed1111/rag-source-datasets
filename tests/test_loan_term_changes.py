"""The answers of fictional-term-loan: each change is in its filing and builds on the last."""

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest

from rag_source_datasets.catalog import DATA_ROOT

FOLDER = DATA_ROOT / "datasets/fictional-term-loan"
CASES = [json.loads(line) for line in (FOLDER / "eval_cases.jsonl").read_text("utf-8").splitlines()]
HEADING = "h2"


class Section(HTMLParser):
    """The text of one section, with its struck-out words kept apart."""

    def __init__(self, section_id: str) -> None:
        super().__init__()
        self._wanted = section_id
        self._is_in = self._is_struck = False
        self.current: list[str] = []
        self.struck: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == HEADING:
            self._is_in = dict(attrs).get("id") == self._wanted
        self._is_struck = self._is_struck or tag == "s"

    def handle_endtag(self, tag: str) -> None:
        self._is_struck = self._is_struck and tag != "s"

    def handle_data(self, data: str) -> None:
        if self._is_in:
            (self.struck if self._is_struck else self.current).append(data)


def in_one_line(parts: list[str]) -> str:
    return re.sub(r"\s+", " ", "".join(parts))


def read(source: str) -> tuple[str, str]:
    """What a section says now, and the words that it strikes out."""
    path, _, section_id = source.partition("#")
    # A redline can strike out the heading of a section, so that it has no heading of its own.
    section = Section("1" if section_id == "6.2" and "ninth" in path else section_id)
    section.feed((FOLDER / path).read_text("utf-8"))
    return in_one_line(section.current), in_one_line(section.struck)


def changes() -> list[tuple[str, dict[str, Any]]]:
    return [(case["id"], change) for case in CASES for change in case["expected_answer"]["changes"]]


def test_there_is_a_case_for_every_filing_in_order():
    filings = [case["context"]["filing"] for case in CASES]
    assert filings == [f"raw/{path.name}" for path in sorted(Path(FOLDER / "raw").iterdir())]
    for number, case in enumerate(CASES):
        assert case["context"]["earlier_filings"] == filings[:number]


@pytest.mark.parametrize(("case_id", "change"), changes())
def test_the_filing_says_so(case_id: str, change: dict[str, Any]):
    current, struck = read(change["source"])
    is_removed = change["after"]["kind"] == "removed"
    assert change["quote"] in (struck if is_removed else current)


def test_each_change_starts_from_the_value_before_it():
    now: dict[tuple[str, str], Any] = {}
    for case_id, change in changes():
        term = (change["facility_id"], change["term_key"])
        assert change["before"] == now.get(term), case_id
        assert change["before"] != change["after"], case_id
        now[term] = change["after"]
    assert len(now) == 9  # seven terms, two of them for both loans


def test_a_case_without_a_change_says_so():
    without = [case for case in CASES if not case["expected_answer"]["changes"]]
    assert [case["expected_outcomes"] for case in without] == [["report_absence"]]
    assert {*CASES[0]["expected_outcomes"]} == {"change_data"}
