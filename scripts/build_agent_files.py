"""Build everything that can be worked out from the data, so nobody keeps a second index by hand.

    uv run scripts/build_agent_files.py           # write the files
    uv run scripts/build_agent_files.py --check   # fail if any of them is out of date (CI)

Reads catalog.toml and the dataset folders. Writes:

    datasets/<name>/eval_cases.jsonl   the dataset's test files, all in one shape
    catalog.json                       catalog.toml plus sizes, paths, counts and downloads
    llms.txt                           a map for an agent that has only its URL
    README.md                          the dataset table, between two marker comments
    docs/eval-case-format.md           the skills table, the same way

Every eval case needs tags and gold data. If one lacks them, nothing is written and the message
says how to fix it.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from pydantic_settings import CliApp, CliImplicitFlag

from eval_adapters import EvalCase
from eval_cases import CaseProblemsError, load_cases
from llms_txt import RAW_URL, llms_txt
from rag_source_datasets.catalog import (
    CHECKSUM_FILE,
    DOWNLOADS_FILE,
    EVAL_CASES_FILE,
    Catalog,
    Dataset,
    RawFiles,
    Settings,
    Skill,
    dataset_folder,
    hash_files,
    ignored_downloads,
    load_catalog,
    load_downloads,
    load_skills,
    sha256_of,
)
from rag_source_datasets.download import needs_contact
from rag_source_datasets.fetch import REPO_URL

RAW_FOLDERS = ("raw/", "derived/")
TABLE_START = "<!-- table built by scripts/build_agent_files.py: do not edit -->"
TABLE_END = "<!-- end of built table -->"
IN_REPO = {
    "in the repo": "Yes",
    "download, then may be committed here": "Not yet: download first",
    "download, never commit": "No: terms unclear",
}


def as_json_lines(cases: Iterable[EvalCase]) -> str:
    return "".join(json.dumps(case.model_dump(), ensure_ascii=False) + "\n" for case in cases)


def count(values: Iterable[str]) -> dict[str, int]:
    return dict(Counter(values).most_common())


def raw_files(dataset: Dataset, folder: Path) -> dict[str, Any]:
    ignored = ignored_downloads(dataset, folder)
    entries = load_downloads(folder)
    missing = [e for e in entries if e.path in ignored or not (folder / e.path).is_file()]
    committed = [name for name in hash_files(folder, skip=ignored) if name.startswith(RAW_FOLDERS)]
    if not missing:
        status = "in the repo"
    elif dataset.raw_files is RawFiles.COMMIT_AFTER_DOWNLOAD:
        status = "download, then may be committed here"
    else:
        status = "download, never commit"
    return {
        "status": status,
        "files_in_repo": len(committed),
        "bytes_in_repo": sum((folder / name).stat().st_size for name in committed),
        "files_to_download": len(missing),
        "needs_sec_contact": needs_contact(missing),
    }


def catalog_entry(name: str, dataset: Dataset, folder: Path, cases: list[EvalCase]) -> dict:
    base = f"datasets/{name}"
    has_evals = (folder / "evals").is_dir()
    return {
        "name": name,
        **dataset.model_dump(mode="json", exclude={"raw_files", "evals"}),
        "may_republish": dataset.may_republish,
        "raw": raw_files(dataset, folder),
        "eval_cases": {
            "count": len(cases),
            "path": f"{base}/{EVAL_CASES_FILE}" if cases else None,
            "sha256": sha256_of(as_json_lines(cases).encode()) if cases else None,
            "case_sets": dict(Counter(case.case_set for case in cases)),
            "skills": count(skill for case in cases for skill in case.skills),
            "difficulty": count(case.difficulty for case in cases if case.difficulty),
            "gold": count(kind for case in cases for kind in case.gold),
            "note": dataset.evals,
            "original_files": [
                f"{base}/{path.relative_to(folder).as_posix()}"
                for path in sorted((folder / "evals").rglob("*"))
                if path.is_file()
            ]
            if has_evals
            else [],
        },
        "paths": {
            "readme": f"{base}/README.md",
            "source_and_licence": f"{base}/SOURCE.md",
            "checksums": f"{base}/{CHECKSUM_FILE}",
            "downloads": f"{base}/{DOWNLOADS_FILE}" if load_downloads(folder) else None,
        },
        "fetch": f"rag-data fetch {name} --to <folder>",
    }


def index_json(entries: dict[str, dict], skills: dict[str, Skill]) -> str:
    index = {
        "about": "Built from catalog.toml. Do not edit. How to use it: AGENTS.md.",
        "repository": REPO_URL,
        "raw_file_url": f"{RAW_URL}/{{commit}}/{{path}}",
        "eval_case_format": "docs/eval-case-format.md",
        "skills": {name: skill.model_dump(mode="json") for name, skill in skills.items()},
        "datasets": entries,
    }
    return json.dumps(index, indent=2, ensure_ascii=False) + "\n"


def between_markers(text: str, rows: list[str]) -> str:
    """Replace what stands between the two marker comments of a hand-written page."""
    before, rest = text.split(TABLE_START)
    after = rest.split(TABLE_END)[1]
    return f"{before}{TABLE_START}\n{'\n'.join(rows)}\n{TABLE_END}{after}"


def dataset_table(entries: dict[str, dict]) -> list[str]:
    return [
        "| Dataset | What it is | Difficulty | Test cases | Raw files here? |",
        "|---|---|---|---|---|",
    ] + [
        f"| [{name}](datasets/{name}/) | {entry['contents']} | "
        f"{entry['difficulty'].capitalize()} | {entry['eval_cases']['count'] or 'None'} | "
        f"{IN_REPO[entry['raw']['status']]} |"
        for name, entry in entries.items()
    ]


def skill_table(skills: dict[str, Skill], cases: list[EvalCase]) -> list[str]:
    totals = Counter(skill for case in cases for skill in case.skills)
    return [
        "| Skill | A right system can | Cases | Metrics it usually moves | Check first |",
        "|---|---|---|---|---|",
    ] + [
        f"| `{name}` | {skill.means} | {totals[name]:,} | {', '.join(skill.metrics)} | "
        f"{skill.check_first} |"
        for name, skill in skills.items()
    ]


def build(catalog: Catalog, repo_root: Path) -> dict[Path, str]:
    """Every generated file and what it should contain."""
    skills = load_skills(repo_root)
    files: dict[Path, str] = {}
    entries: dict[str, dict] = {}
    every_case: list[EvalCase] = []
    problems: list[str] = []
    for name, dataset in catalog.datasets.items():
        folder = dataset_folder(repo_root, name)
        cases, found = load_cases(folder, skills)
        problems += found
        every_case += cases
        if cases:
            files[folder / EVAL_CASES_FILE] = as_json_lines(cases)
        entries[name] = catalog_entry(name, dataset, folder, cases)
    if problems:
        raise CaseProblemsError(problems)
    readme, guide = repo_root / "README.md", repo_root / "docs/eval-case-format.md"
    files[repo_root / "catalog.json"] = index_json(entries, skills)
    files[repo_root / "llms.txt"] = llms_txt(entries)
    files[readme] = between_markers(readme.read_text("utf-8"), dataset_table(entries))
    files[guide] = between_markers(guide.read_text("utf-8"), skill_table(skills, every_case))
    return files


class BuildCommand(Settings):
    """Build the files that agents and people read from the catalog and the data."""

    check: CliImplicitFlag[bool] = False

    def cli_cmd(self) -> None:
        try:
            files = build(load_catalog(self.repo_root), self.repo_root)
        except CaseProblemsError as exc:
            sys.exit(str(exc))
        stale = [
            path
            for path, text in files.items()
            if not path.is_file() or path.read_text("utf-8") != text
        ]
        names = [path.relative_to(self.repo_root).as_posix() for path in stale]
        if self.check and stale:
            print(f"Out of date: {', '.join(names)}", file=sys.stderr)
            sys.exit("Run: uv run scripts/build_agent_files.py")
        for path in stale:
            path.write_text(files[path], "utf-8")
        print(f"Updated: {', '.join(names)}" if stale else "Everything is up to date.")


if __name__ == "__main__":
    CliApp.run(BuildCommand)
