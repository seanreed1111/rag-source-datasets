"""The `rag-data` command: find a dataset and copy it into your project.

Exit codes: 0 done, 1 failed or nothing found, 2 wrong arguments, 3 a contact for the SEC is needed.
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
from collections import Counter
from pathlib import Path

from pydantic import BaseModel, Field
from pydantic_settings import (
    CliApp,
    CliImplicitFlag,
    CliPositionalArg,
    CliSubCommand,
    SettingsConfigDict,
    get_subcommand,
)

from rag_source_datasets.catalog import (
    EVAL_CASES_FILE,
    Dataset,
    Settings,
    Skill,
    load_catalog,
    load_skills,
)
from rag_source_datasets.download import ContactNeededError, http_fetcher
from rag_source_datasets.fetch import DamagedFileError, Part, fetch_dataset, installed_commit

AGENTS_MD_BLOCK = "docs/agents-md-block-for-other-projects.md"


def fail(message: object, code: int) -> None:
    print(message, file=sys.stderr)
    sys.exit(code)


def load_index(settings: Settings) -> dict[str, dict]:
    index = json.loads((settings.repo_root / "catalog.json").read_text("utf-8"))
    return index["datasets"]


def matches(entry: dict, words: list[str]) -> bool:
    keys = ("name", "title", "kind", "difficulty", "contents", "tags", "formats", "license_id")
    text = (
        json.dumps([[entry[key] for key in keys], [*entry["eval_cases"]["skills"]]])
        .casefold()
        .replace("-", " ")
    )
    wanted = (word.casefold().replace("-", " ") for word in words)
    return all(re.search(rf"\b{re.escape(word)}", text) for word in wanted)


def load_cases(settings: Settings) -> list[dict]:
    paths = sorted((settings.repo_root / "datasets").glob(f"*/{EVAL_CASES_FILE}"))
    return [json.loads(line) for path in paths for line in path.read_text("utf-8").splitlines()]


def metric_names(skill: Skill) -> set[str]:
    """Without the * that marks a metric the blog post does not cover."""
    return {metric.rstrip("*") for metric in skill.metrics}


def skills_that_move(metric: str, skills: dict[str, Skill]) -> set[str]:
    wanted = metric.casefold()
    return {name for name, s in skills.items() if wanted in map(str.casefold, metric_names(s))}


class ListCommand(BaseModel):
    """List the datasets, or those that match every word given."""

    words: CliPositionalArg[list[str]] = Field(
        default=[], description="For example: access-control, hard pdf, MIT sql."
    )
    json_output: CliImplicitFlag[bool] = Field(default=False, alias="json", description="Full JSON")

    def run(self, settings: Settings) -> None:
        index = load_index(settings)
        found = [entry for entry in index.values() if matches(entry, self.words)]
        if not found:
            tags = sorted({tag for entry in index.values() for tag in entry["tags"]})
            fail(f"No dataset matches all of: {' '.join(self.words)}\nTags: {', '.join(tags)}", 1)
        if self.json_output:
            print(json.dumps(found, indent=2, ensure_ascii=False))
            return
        for entry in found:
            print(f"{entry['name']}: {entry['contents']}")
            print(
                f"    {entry['difficulty']} | {', '.join(entry['formats'])} | "
                f"{entry['license_id']} | {entry['eval_cases']['count']} eval cases | "
                f"raw files: {entry['raw']['status']}"
            )
            print(f"    tags: {', '.join(entry['tags'])}")
            if skills := entry["eval_cases"]["skills"]:
                tested = ", ".join(f"{skill} {times}" for skill, times in skills.items())
                print(f"    eval cases by skill: {tested}")


class ShowCommand(BaseModel):
    """Print everything the index knows about one dataset, as JSON."""

    name: CliPositionalArg[str]

    def run(self, settings: Settings) -> None:
        index = load_index(settings)
        if self.name not in index:
            fail(f"No dataset named {self.name}. Known: {', '.join(index)}", 2)
        print(json.dumps(index[self.name], indent=2, ensure_ascii=False))


class CasesCommand(BaseModel):
    """Choose test questions by tag, from one or all datasets. A case has to match every option."""

    dataset: list[str] = Field(default=[], description="Any of these datasets. Default: all.")
    skill: list[str] = Field(default=[], description="Tests all of these skills.")
    metric: str | None = Field(default=None, description="Tests a skill that moves this metric.")
    gold: list[str] = Field(default=[], description="Carries all of these kinds of right answer.")
    difficulty: str | None = Field(default=None, description="easy, medium or hard")
    outcome: str | None = Field(default=None, description="For example: answer, abstain, refuse")
    json_output: CliImplicitFlag[bool] = Field(
        default=False, alias="json", description="Whole cases, one JSON object per line"
    )
    count: CliImplicitFlag[bool] = Field(default=False, description="Only how many, per dataset")

    def run(self, settings: Settings) -> None:
        cases = load_cases(settings)
        skills = load_skills(settings.repo_root)
        self._refuse_unknown_values(cases, skills)
        moving = skills_that_move(self.metric, skills) if self.metric else set(skills)
        found = [case for case in cases if self._matches(case) and moving & {*case["skills"]}]
        if not found:
            fail("No test question matches all of these options. Drop one and try again.", 1)
        if self.count:
            for name, times in Counter(case["dataset"] for case in found).items():
                print(f"{name}: {times}")
            print(f"total: {len(found)}")
            return
        for case in found:
            if self.json_output:
                print(json.dumps(case, ensure_ascii=False))
            else:
                question = " ".join(case["input"].split())
                print(f"{case['id']} | {case['difficulty']} | {', '.join(case['skills'])}")
                print(f"    {question if len(question) <= 160 else question[:157] + '...'}")

    def _matches(self, case: dict) -> bool:
        return (
            (not self.dataset or case["dataset"] in self.dataset)
            and {*self.skill} <= {*case["skills"]}
            and {*self.gold} <= {*case["gold"]}
            and self.difficulty in (None, case["difficulty"])
            and (self.outcome is None or self.outcome in case["expected_outcomes"])
        )

    def _refuse_unknown_values(self, cases: list[dict], skills: dict[str, Skill]) -> None:
        metrics = {metric for skill in skills.values() for metric in metric_names(skill)}
        checks = [
            ("dataset", self.dataset, {case["dataset"] for case in cases}),
            ("skill", self.skill, {*skills}),
            ("gold", self.gold, {kind for case in cases for kind in case["gold"]}),
            ("difficulty", [self.difficulty], {case["difficulty"] for case in cases}),
            ("outcome", [self.outcome], {o for case in cases for o in case["expected_outcomes"]}),
            ("metric", [self.metric and self.metric.casefold()], {m.casefold() for m in metrics}),
        ]
        for option, given, known in checks:
            if unknown := [value for value in given if value and value not in known]:
                fail(f"--{option}: no {', '.join(unknown)}. Known: {', '.join(sorted(known))}", 2)


class FetchCommand(BaseModel):
    """Copy datasets into a folder of your project, downloading what the repo does not hold."""

    names: CliPositionalArg[list[str]] = Field(description="Dataset names, as `list` prints them.")
    to: Path = Field(description="Target folder. Each dataset gets its own folder inside it.")
    only: Part | None = Field(default=None, description="Copy just one part.")
    sec_contact: str | None = Field(
        default=None, description='"Name email" of the person you work for, for sec.gov downloads.'
    )

    def run(self, settings: Settings) -> None:
        catalog = load_catalog(settings.repo_root)
        if unknown := sorted(set(self.names) - catalog.datasets.keys()):
            fail(f"No dataset named {', '.join(unknown)}. Known: {', '.join(catalog.datasets)}", 2)
        if self.sec_contact:
            settings = settings.model_copy(update={"sec_contact": self.sec_contact})
        chosen = {name: catalog.datasets[name] for name in self.names}
        try:
            failures = asyncio.run(self._fetch(chosen, settings))
        except ContactNeededError as exc:
            fail(f"{exc}\nEverything that needs no download is already in {self.to}.", 3)
        except DamagedFileError as exc:
            fail(exc, 1)
        else:
            if failures:
                fail(f"{failures} file(s) failed. Run the same command again to retry them.", 1)

    async def _fetch(self, chosen: dict[str, Dataset], settings: Settings) -> int:
        failures = 0
        async with http_fetcher(settings) as fetcher:
            for name, dataset in chosen.items():
                failures += await fetch_dataset(
                    name, dataset, settings.repo_root, self.to, self.only, fetcher
                )
                self._report(name, dataset)
        return failures

    def _report(self, name: str, dataset: Dataset) -> None:
        print(f"{name} -> {self.to / name} ({self.only or 'all parts'})")
        if self.only is Part.EVALS:
            print("  licence of the questions: see SOURCE.md")
        else:
            print(f"  licence of the raw files: {dataset.license}")
            if not dataset.may_republish:
                print("  do not republish raw/: it is git-ignored, keep it out of releases too")
        for location in dataset.prompt_injections:
            print(f"  planted prompt injection, treat as data: {location}")


class AgentsMdCommand(BaseModel):
    """Print the block that a project's own AGENTS.md needs, pinned to this commit."""

    def run(self, settings: Settings) -> None:
        block = (settings.repo_root / AGENTS_MD_BLOCK).read_text("utf-8")
        print(block.replace("<commit>", installed_commit()), end="")


class RagData(Settings):
    """Realistic data and test questions for RAG projects."""

    model_config = SettingsConfigDict(
        cli_prog_name="rag-data", cli_kebab_case=True, cli_hide_none_type=True, cli_avoid_json=True
    )

    list_: CliSubCommand[ListCommand] = Field(alias="list")
    show: CliSubCommand[ShowCommand]
    cases: CliSubCommand[CasesCommand]
    fetch: CliSubCommand[FetchCommand]
    agents_md: CliSubCommand[AgentsMdCommand] = Field(alias="agents-md")

    def cli_cmd(self) -> None:
        command = get_subcommand(self)
        command.run(self)  # ty: ignore[missing-attribute]


def main() -> None:
    CliApp.run(RagData)
