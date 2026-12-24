"""The catalog, the download lists and the checksum files, as typed objects.

Shared by download_datasets.py and verify_datasets.py. It reads files and does no network work.
"""

from __future__ import annotations

import hashlib
import tomllib
from datetime import date
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent
CHECKSUM_FILE = "checksums.sha256"
DOWNLOADS_FILE = "downloads.toml"
CHECKSUMMED_FOLDERS = ("raw", "derived", "evals")


class Settings(BaseSettings):
    """Everything configurable, read once at startup from RAG_DATASETS_* variables or .env."""

    model_config = SettingsConfigDict(
        env_prefix="RAG_DATASETS_", env_file=REPO_ROOT / ".env", extra="ignore"
    )

    repo_root: Path = REPO_ROOT
    sec_contact: str | None = Field(
        default=None, description="Name and email that the SEC asks automated clients to send."
    )
    timeout_seconds: float = 120.0
    seconds_between_requests: float = Field(default=0.5, ge=0.1)


def _stays_inside_dataset(value: str) -> str:
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or path.parts[:1] != ("raw",):
        raise ValueError(f"{value!r} must be a relative path under raw/")
    return value


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Source(_Strict):
    """One address to try. With zip_member_suffix, the file is the one such member of a ZIP."""

    url: str = Field(pattern=r"^https://")
    zip_member_suffix: str | None = None


class DownloadFile(_Strict):
    path: Annotated[str, AfterValidator(_stays_inside_dataset)]
    title: str
    sources: tuple[Source, ...] = Field(min_length=1)
    id: str | None = None
    sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    expect_text: str | None = None


class Kind(StrEnum):
    REAL = "real"
    MADE_UP = "made-up"


class RawFiles(StrEnum):
    """Where a dataset's raw files are."""

    COMMITTED = "committed"
    COMMIT_AFTER_DOWNLOAD = "commit-after-download"  # may be committed, once someone fetches them
    DOWNLOAD_ONLY = "download-only"  # reuse terms unclear: git-ignored


class Dataset(_Strict):
    title: str
    kind: Kind
    difficulty: str
    contents: str
    formats: tuple[str, ...]
    license: str
    raw_files: RawFiles
    retrieved: date | None = None
    evals: str | None = None
    prompt_injections: tuple[str, ...] = ()
    used_in: tuple[str, ...] = ()


class Catalog(_Strict):
    datasets: dict[str, Dataset]


def load_catalog(repo_root: Path) -> Catalog:
    return Catalog.model_validate(tomllib.loads((repo_root / "catalog.toml").read_text("utf-8")))


def dataset_folder(repo_root: Path, name: str) -> Path:
    return repo_root / "datasets" / name


def load_downloads(folder: Path) -> tuple[DownloadFile, ...]:
    path = folder / DOWNLOADS_FILE
    if not path.is_file():
        return ()
    entries = tomllib.loads(path.read_text("utf-8"))["files"]
    return tuple(DownloadFile.model_validate(entry) for entry in entries)


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_files(folder: Path, *, skip: frozenset[str] = frozenset()) -> dict[str, str]:
    """Checksum of every data file, keyed by its path inside the dataset folder."""
    files = (
        path
        for part in CHECKSUMMED_FOLDERS
        for path in (folder / part).rglob("*")
        if path.is_file() and path.name != ".gitkeep"
    )
    hashes = {path.relative_to(folder).as_posix(): path for path in files}
    return {name: sha256_of(hashes[name].read_bytes()) for name in sorted(hashes.keys() - skip)}


def read_checksums(folder: Path) -> dict[str, str]:
    path = folder / CHECKSUM_FILE
    if not path.is_file():
        return {}
    pairs = (line.split("  ", 1) for line in path.read_text("utf-8").splitlines())
    return {name: digest for digest, name in pairs}


def write_checksums(folder: Path, hashes: dict[str, str]) -> None:
    """Same format as sha256sum, so `sha256sum --check checksums.sha256` works too."""
    lines = (f"{digest}  {name}\n" for name, digest in sorted(hashes.items()))
    (folder / CHECKSUM_FILE).write_text("".join(lines), "utf-8")


def ignored_downloads(dataset: Dataset, folder: Path) -> frozenset[str]:
    """Files that git ignores, so checksums.sha256 leaves them out."""
    if dataset.raw_files is not RawFiles.DOWNLOAD_ONLY:
        return frozenset()
    return frozenset(entry.path for entry in load_downloads(folder))
