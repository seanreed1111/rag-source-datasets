"""Copy a dataset into another project, and download whatever this repo may not hold."""

from __future__ import annotations

import json
import shutil
from enum import StrEnum
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

from rag_source_datasets.catalog import (
    CHECKSUM_FILE,
    CHECKSUMMED_FOLDERS,
    EVAL_CASES_FILE,
    NOT_DATA,
    Dataset,
    dataset_folder,
    hash_files,
    load_downloads,
    read_checksums,
    write_checksums,
)
from rag_source_datasets.download import Fetcher, download_missing

REPO_URL = "https://github.com/seanreed1111/rag-source-datasets"
MANIFEST_FILE = "rag-data.json"
DOWNLOADS_FILE = "downloads.toml"
UNKNOWN_COMMIT = "unknown"


class Part(StrEnum):
    RAW = "raw"
    EVALS = "evals"


FOLDERS = {None: CHECKSUMMED_FOLDERS, Part.RAW: ("raw", "derived"), Part.EVALS: ("evals",)}


class DamagedFileError(RuntimeError):
    """A copied file does not match the checksum recorded in the repo."""


def installed_commit() -> str:
    """The commit this tool was installed from, as uv and pip record it."""
    try:
        record = distribution("rag-source-datasets").read_text("direct_url.json")
    except PackageNotFoundError:
        return UNKNOWN_COMMIT
    return json.loads(record or "{}").get("vcs_info", {}).get("commit_id", UNKNOWN_COMMIT)


def copy_committed(source: Path, target: Path, part: Part | None) -> int:
    """Copy the files the repo holds and check them against its checksums. Returns how many."""
    target.mkdir(parents=True, exist_ok=True)
    extras = ["README.md", "SOURCE.md", "LICENSE"]
    extras += [DOWNLOADS_FILE] if part is not Part.EVALS else []
    extras += [EVAL_CASES_FILE] if part is not Part.RAW else []
    files = [source / name for name in extras]
    for folder in FOLDERS[part]:
        files += (source / folder).rglob("*")
    for path in files:
        if path.is_file() and path.name not in NOT_DATA:
            copy = target / path.relative_to(source)
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, copy)
    copied = hash_files(target)
    wanted = {*FOLDERS[part], *extras}
    expected = {
        name: digest
        for name, digest in read_checksums(source).items()
        if name.split("/")[0] in wanted
    }
    for name, digest in expected.items():
        if copied.get(name) != digest:
            raise DamagedFileError(f"{target / name} does not match its recorded checksum")
    return len(expected)


def keep_out_of_git(target: Path) -> None:
    raw = target / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    (raw / ".gitignore").write_text(
        "# Free to download, but the owner does not clearly allow republishing. See ../SOURCE.md.\n"
        "*\n",
        "utf-8",
    )


def record(to: Path, name: str, dataset: Dataset, part: Part | None, missing: int) -> None:
    """Note what was fetched and from which commit, next to the datasets."""
    path = to / MANIFEST_FILE
    manifest = json.loads(path.read_text("utf-8")) if path.is_file() else {"datasets": {}}
    commit = installed_commit()
    before = manifest["datasets"].get(name, {})
    if before.get("commit") == commit and before["part"] != part:
        part = None  # the other part is already there
    manifest["datasets"][name] = {
        "commit": commit,
        "part": part or "all",
        "missing_files": missing,
        "license_id": dataset.license_id,
        "may_republish_raw_files": dataset.may_republish,
    }
    manifest = {"source": REPO_URL, "datasets": dict(sorted(manifest["datasets"].items()))}
    path.write_text(json.dumps(manifest, indent=2) + "\n", "utf-8")


async def fetch_dataset(
    name: str, dataset: Dataset, data_root: Path, to: Path, part: Part | None, fetcher: Fetcher
) -> int:
    """Copy, download, record checksums. Returns how many downloads failed."""
    target = to / name
    checked = copy_committed(dataset_folder(data_root, name), target, part)
    print(f"{name}: {checked} files copied, all match their recorded checksums")
    if not dataset.may_republish and part is not Part.EVALS:
        keep_out_of_git(target)
    failures = 0
    try:
        if part is not Part.EVALS:
            failures = await download_missing(target, fetcher)
    finally:  # what did arrive is recorded, even if a download needs a contact first
        write_checksums(target, hash_files(target))
        # downloads.toml is there only if the raw files were asked for, now or earlier
        missing = sum(not (target / entry.path).is_file() for entry in load_downloads(target))
        record(to, name, dataset, part, missing)
    return failures


__all__ = ["CHECKSUM_FILE", "MANIFEST_FILE", "Part", "fetch_dataset", "installed_commit"]
