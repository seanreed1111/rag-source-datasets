"""Check the catalog, the folder layout and every file's checksum. CI runs this.

uv run scripts/verify_datasets.py
uv run scripts/verify_datasets.py --update   # record new checksums after a deliberate change
"""

from __future__ import annotations

import sys
from pathlib import Path

from pydantic_settings import CliApp, CliImplicitFlag

from rag_source_datasets.catalog import (
    Catalog,
    Dataset,
    RawFiles,
    Settings,
    dataset_folder,
    hash_files,
    ignored_downloads,
    load_catalog,
    load_downloads,
    read_checksums,
    sha256_of,
    write_checksums,
)


def compare(recorded: dict[str, str], actual: dict[str, str]) -> list[str]:
    missing = [f"{name}: missing" for name in recorded.keys() - actual.keys()]
    extra = [f"{name}: not in checksums.sha256" for name in actual.keys() - recorded.keys()]
    changed = [
        f"{name}: changed" for name in recorded.keys() & actual.keys()
        if recorded[name] != actual[name]
    ]  # fmt: skip
    return sorted(missing + extra + changed)


def check_downloads(folder: Path) -> tuple[list[str], int]:
    """Problems in downloaded files that have a pinned checksum, and how many are not here."""
    problems: list[str] = []
    absent = 0
    for entry in load_downloads(folder):
        path = folder / entry.path
        if not path.is_file():
            absent += 1
        elif entry.sha256 and sha256_of(path.read_bytes()) != entry.sha256:
            problems.append(f"{entry.path}: does not match downloads.toml")
    return problems, absent


def check_dataset(dataset: Dataset, folder: Path) -> tuple[list[str], str]:
    problems = [
        f"{name}: missing" for name in ("README.md", "SOURCE.md") if not (folder / name).is_file()
    ]
    actual = hash_files(folder, skip=ignored_downloads(dataset, folder))
    problems += compare(read_checksums(folder), actual)
    download_problems, absent = check_downloads(folder)
    problems += download_problems
    if dataset.raw_files is RawFiles.COMMITTED:
        return problems, f"{len(actual)} files"
    return problems, f"{len(actual)} files, {absent} raw files not downloaded"


def check_layout(catalog: Catalog, repo_root: Path) -> list[str]:
    folders = {path.name for path in (repo_root / "datasets").iterdir() if path.is_dir()}
    listed = catalog.datasets.keys()
    return [f"datasets/{name}: not in catalog.toml" for name in sorted(folders - listed)] + [
        f"catalog.toml: {name} has no folder" for name in sorted(listed - folders)
    ]


class VerifyCommand(Settings):
    """Check every dataset against the catalog and its recorded checksums."""

    update: CliImplicitFlag[bool] = False

    def cli_cmd(self) -> None:
        catalog = load_catalog(self.repo_root)
        problems = check_layout(catalog, self.repo_root)
        for name, dataset in catalog.datasets.items():
            folder = dataset_folder(self.repo_root, name)
            if not folder.is_dir():
                continue
            if self.update:
                write_checksums(folder, hash_files(folder, skip=ignored_downloads(dataset, folder)))
            found, summary = check_dataset(dataset, folder)
            print(f"{'FAIL' if found else 'ok':4} {name}: {summary}")
            problems += [f"{name}/{problem}" for problem in found]
        if problems:
            sys.exit("\n".join(problems))


if __name__ == "__main__":
    CliApp.run(VerifyCommand)
