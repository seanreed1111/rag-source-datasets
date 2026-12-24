"""What an agent in another project relies on: the index, the eval cases and `rag-data`."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from build_agent_files import build
from eval_adapters import EvalCase, Outcome
from eval_cases import CaseProblemsError, load_cases
from rag_source_datasets.catalog import (
    DATA_ROOT,
    dataset_folder,
    load_catalog,
    load_downloads,
    load_skills,
    read_checksums,
)
from rag_source_datasets.download import DownloadError
from rag_source_datasets.fetch import DamagedFileError, Part, copy_committed, fetch_dataset

CATALOG = load_catalog(DATA_ROOT)
SKILLS = load_skills(DATA_ROOT)
INDEX = json.loads((DATA_ROOT / "catalog.json").read_text("utf-8"))["datasets"]
WITH_CASES = [name for name, entry in INDEX.items() if entry["eval_cases"]["count"]]


class NoNetwork:
    async def fetch(self, url: str) -> bytes:
        raise DownloadError(f"{url}: no network in tests")


def cases_of(name: str) -> list[EvalCase]:
    text = (DATA_ROOT / "datasets" / name / "eval_cases.jsonl").read_text("utf-8")
    return [EvalCase.model_validate_json(line) for line in text.splitlines()]


def test_generated_files_are_up_to_date():
    stale = [
        str(path) for path, text in build(CATALOG, DATA_ROOT).items() if path.read_text() != text
    ]
    assert stale == [], "run: uv run scripts/build_agent_files.py"


@pytest.mark.parametrize("name", WITH_CASES)
def test_eval_cases_have_unique_ids_and_name_real_files(name: str):
    folder = dataset_folder(DATA_ROOT, name)
    downloadable = {entry.path for entry in load_downloads(folder)}
    cases = cases_of(name)
    assert len({case.id for case in cases}) == len(cases) == INDEX[name]["eval_cases"]["count"]
    for case in cases:
        assert case.expected_outcomes
        assert (folder / case.source_file).is_file()
        for source in case.expected_sources + case.must_not_cite:
            path = source.split("#")[0]
            assert path in downloadable or (folder / path).is_file(), f"{case.id}: {source}"


def test_sql_answers_are_real_results_not_the_query_to_grade():
    answers = {case.id: case.expected_answer for case in cases_of("northwind-sales-workbook")}
    assert answers["northwind-sales-workbook/sql/sql-01"] == 25182.50
    assert answers["northwind-sales-workbook/sql/sql-04"] == 64759


def test_the_format_guide_explains_every_field_and_outcome():
    guide = (DATA_ROOT / "docs/eval-case-format.md").read_text("utf-8")
    for word in [*EvalCase.model_fields, *Outcome]:
        assert f"`{word}`" in guide


async def test_fetch_copies_one_part_and_records_where_it_came_from(tmp_path: Path):
    name = "northwind-sales-workbook"
    failures = await fetch_dataset(
        name, CATALOG.datasets[name], DATA_ROOT, tmp_path, Part.EVALS, NoNetwork()
    )
    assert failures == 0
    assert not (tmp_path / name / "raw").exists()
    assert (tmp_path / name / "eval_cases.jsonl").is_file()
    assert "evals/retrieval.jsonl" in read_checksums(tmp_path / name)
    manifest = json.loads((tmp_path / "rag-data.json").read_text())
    assert manifest["datasets"][name]["may_republish_raw_files"] is True
    assert "eval_cases.jsonl" in read_checksums(tmp_path / name)
    assert (tmp_path / name / "LICENSE").is_file()


async def test_fetching_one_part_keeps_the_record_of_the_other(tmp_path: Path):
    name = "northwind-sales-workbook"
    for part in (None, Part.EVALS):
        await fetch_dataset(name, CATALOG.datasets[name], DATA_ROOT, tmp_path, part, NoNetwork())
    manifest = json.loads((tmp_path / "rag-data.json").read_text())
    assert manifest["datasets"][name]["part"] == "all"


async def test_files_that_may_not_be_republished_stay_out_of_git(tmp_path: Path):
    name = "fda-labels-pdf"
    await fetch_dataset(name, CATALOG.datasets[name], DATA_ROOT, tmp_path, None, NoNetwork())
    assert (tmp_path / name / "raw/.gitignore").read_text().splitlines()[-1] == "*"
    here = len(list((tmp_path / name / "raw").glob("*.pdf")))
    manifest = json.loads((tmp_path / "rag-data.json").read_text())
    assert manifest["datasets"][name]["missing_files"] == 50 - here


def test_a_damaged_copy_is_noticed(tmp_path: Path):
    source = tmp_path / "source"
    copy_committed(dataset_folder(DATA_ROOT, "company-knowledge-base"), source, None)
    checksums = dataset_folder(DATA_ROOT, "company-knowledge-base") / "checksums.sha256"
    (source / "checksums.sha256").write_text(checksums.read_text())
    (source / "raw/pto_policy.md").write_text("30 days for everyone")
    with pytest.raises(DamagedFileError, match=r"pto_policy\.md"):
        copy_committed(source, tmp_path / "copy", None)


def rag_data(*arguments: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    code = "from rag_source_datasets.cli import main; main()"
    return subprocess.run(  # noqa: S603
        [sys.executable, "-c", code, *arguments], cwd=cwd, capture_output=True, text=True
    )


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        (("access-control", "xlsx"), set()),
        (("access control", "easy"), {"online-shop-database", "company-knowledge-base"}),
        (("cc-by",), {"codiesp-clinical-cases"}),
    ],
)
def test_list_finds_by_tag_format_difficulty_and_licence(
    tmp_path: Path, words: tuple[str, ...], expected: set[str]
):
    result = rag_data("list", *words, "--json", cwd=tmp_path)
    assert result.returncode == (0 if expected else 1)
    found = {entry["name"] for entry in json.loads(result.stdout)} if expected else set()
    assert found == expected


def test_quantum_without_a_contact_explains_what_to_do(tmp_path: Path):
    result = rag_data("fetch", "quantum-term-loan", "--to", "data", cwd=tmp_path)
    if INDEX["quantum-term-loan"]["raw"]["files_to_download"]:
        assert result.returncode == 3
        assert "ask the person you work for" in result.stderr
    assert (tmp_path / "data/quantum-term-loan/eval_cases.jsonl").is_file()


def test_unknown_names_are_usage_errors(tmp_path: Path):
    assert rag_data("fetch", "nope", "--to", "data", cwd=tmp_path).returncode == 2
    assert rag_data("show", "nope", cwd=tmp_path).returncode == 2


def test_the_block_for_other_projects_names_a_commit(tmp_path: Path):
    block = rag_data("agents-md", cwd=tmp_path).stdout
    assert "rag-source-datasets@" in block
    assert "<commit>" not in block


def test_every_case_is_tagged_and_carries_gold_data():
    for name in WITH_CASES:
        for case in cases_of(name):
            assert set(case.skills) <= SKILLS.keys(), case.id
            assert case.skills, case.id
            assert case.difficulty, case.id
            assert case.gold == case.gold_data(), case.id


GOOD_QUESTION = {
    "id": "late-orders",
    "case_set": "answer",
    "input": "How many orders were late?",
    "skills": ["calculation"],
    "difficulty": "medium",
    "expected_outcomes": ["answer"],
    "expected_answer": 3,
}


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"skills": []}, 'has no skills.*add "skills" and "difficulty".*Skills: lookup'),
        ({"difficulty": None}, "has no difficulty.*easy, medium, hard"),
        ({"skills": ["maths"]}, "unknown skill, 'maths'.*add it to skills.toml"),
        ({"expected_answer": None}, "nothing to check it with.*expected_sources"),
        ({"id": None}, 'line 1: give it an "id" and a "case_set"'),
        ({"expected_sources": ["raw/nope.md#top"]}, "files that do not exist.*raw/nope.md"),
        ({"expected_outcomes": []}, "does not have the right shape.*expected_outcomes"),
        ({"dificulty": "hard"}, "does not have the right shape.*dificulty"),
    ],
)
def test_a_new_question_without_tags_or_gold_is_refused(
    tmp_path: Path, change: dict[str, object], message: str
):
    new_cases = tmp_path / "shop/evals/cases.jsonl"
    new_cases.parent.mkdir(parents=True)
    new_cases.write_text(json.dumps(GOOD_QUESTION))
    cases, problems = load_cases(tmp_path / "shop", SKILLS)
    assert problems == []
    assert (cases[0].id, cases[0].gold) == ("shop/answer/late-orders", ["outcome", "answer"])

    new_cases.write_text(json.dumps(GOOD_QUESTION | change))
    _, problems = load_cases(tmp_path / "shop", SKILLS)
    assert re.search(message, "\n".join(problems), re.DOTALL)


def test_an_untagged_question_stops_the_build(tmp_path: Path):
    shutil.copytree(DATA_ROOT / "datasets/company-knowledge-base", tmp_path / "datasets/kb")
    for name in ("skills.toml", "README.md", "docs"):
        source = DATA_ROOT / name
        (shutil.copytree if source.is_dir() else shutil.copy)(source, tmp_path / name)
    catalog = CATALOG.model_copy(
        update={"datasets": {"kb": CATALOG.datasets["company-knowledge-base"]}}
    )
    untagged = {k: v for k, v in GOOD_QUESTION.items() if k not in ("skills", "difficulty")}
    build(catalog, tmp_path)
    (tmp_path / "datasets/kb/evals/cases.jsonl").write_text(json.dumps(untagged))
    with pytest.raises(CaseProblemsError, match=r"has no skills(.|\n)*#tag-a-question"):
        build(catalog, tmp_path)


def test_every_skill_is_used_and_documented():
    used = {skill for name in WITH_CASES for case in cases_of(name) for skill in case.skills}
    assert used == SKILLS.keys()


def chosen(*options: str, cwd: Path) -> list[dict]:
    result = rag_data("cases", *options, "--json", cwd=cwd)
    assert result.returncode == 0, result.stderr
    return [json.loads(line) for line in result.stdout.splitlines()]


def test_cases_can_be_chosen_by_tag(tmp_path: Path):
    both = chosen("--skill", "table-reading", "--skill", "calculation", cwd=tmp_path)
    assert both
    assert all({"table-reading", "calculation"} <= {*case["skills"]} for case in both)
    recall = chosen(
        "--metric", "recall@k", "--gold", "source", "--difficulty", "hard", cwd=tmp_path
    )
    assert all("Recall@k" in str([SKILLS[s].metrics for s in case["skills"]]) for case in recall)
    assert all(case["expected_sources"] and case["difficulty"] == "hard" for case in recall)
    assert rag_data("cases", "--skill", "nope", cwd=tmp_path).returncode == 2
    nothing = ("--dataset", "northwind-sales-workbook", "--skill", "access-control")
    assert rag_data("cases", *nothing, cwd=tmp_path).returncode == 1


def test_llms_txt_follows_the_format_and_its_links_open():
    text = (DATA_ROOT / "llms.txt").read_text("utf-8")
    prose = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    assert re.findall(r"^# .*", prose, re.MULTILINE) == ["# rag-source-datasets"]
    assert text.splitlines()[2].startswith("> ")
    assert "{{" not in text
    links = re.findall(r"\]\((.*?)\)", text)
    here = "https://raw.githubusercontent.com/seanreed1111/rag-source-datasets/main/"
    assert all(link.startswith("https://") for link in links)
    paths = [link.removeprefix(here) for link in links if link.startswith(here)]
    assert all((DATA_ROOT / path).is_file() for path in paths)
    assert {f"datasets/{name}/README.md" for name in INDEX} <= {*paths}
