"""Download the raw files that this repo does not hold.

    uv run scripts/download_datasets.py quantum-term-loan

Files that are already there with the right checksum are left alone, so a run can be repeated.
"""

from __future__ import annotations

import asyncio
import html
import io
import re
import sys
import zipfile
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Protocol
from urllib.parse import urlsplit

import httpx2
from pydantic import Field
from pydantic_settings import CliApp, CliPositionalArg

from dataset_catalog import (
    Catalog,
    Dataset,
    DownloadFile,
    RawFiles,
    Settings,
    Source,
    dataset_folder,
    hash_files,
    ignored_downloads,
    load_catalog,
    load_downloads,
    sha256_of,
    write_checksums,
)

USER_AGENT = "rag-source-datasets/0.1 (+https://github.com/seanreed1111/rag-source-datasets)"
MAX_BYTES = 95 * 1024 * 1024  # GitHub refuses files over 100 MB
ATTEMPTS = 3


class DownloadError(RuntimeError):
    """A file could not be fetched, or was not the file we expected."""


class Fetcher(Protocol):
    async def fetch(self, url: str) -> bytes: ...


class HttpFetcher:
    """Fetches one file at a time, with a pause between requests and retries on 429 and 5xx."""

    def __init__(
        self,
        client: httpx2.AsyncClient,
        settings: Settings,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._client = client
        self._settings = settings
        self._sleep = sleep

    def _user_agent(self, url: str) -> str:
        host = urlsplit(url).hostname or ""
        if host != "sec.gov" and not host.endswith(".sec.gov"):
            return USER_AGENT
        if not self._settings.sec_contact:
            raise DownloadError(
                "sec.gov asks automated clients for a contact. Set RAG_DATASETS_SEC_CONTACT "
                'in .env, for example "Jane Doe jane@example.com" (see .env.example).'
            )
        return self._settings.sec_contact

    async def fetch(self, url: str) -> bytes:
        headers = {"User-Agent": self._user_agent(url)}
        problem = ""
        for attempt in range(ATTEMPTS):
            await self._sleep(self._settings.seconds_between_requests * 4**attempt)
            try:
                response = await self._client.get(url, headers=headers)
            except httpx2.TransportError as exc:
                problem = f"{type(exc).__name__}: {exc}"
                continue
            if response.is_success:
                return response.content
            problem = f"HTTP {response.status_code}"
            if response.status_code != 429 and response.status_code < 500:
                break
        raise DownloadError(f"{url}: {problem}")


def unpack(data: bytes, source: Source) -> bytes:
    """The file itself: the response, or the one matching member of a ZIP response."""
    if source.zip_member_suffix is None:
        return data
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise DownloadError(f"{source.url}: not a ZIP file") from exc
    with archive:
        members = [
            member
            for member in archive.infolist()
            if member.filename.lower().endswith(source.zip_member_suffix)
        ]
        if len(members) != 1 or members[0].file_size > MAX_BYTES:
            raise DownloadError(f"{source.url}: expected one {source.zip_member_suffix} member")
        return archive.read(members[0])


def visible_text(data: bytes) -> str:
    without_tags = re.sub(r"<[^>]*>", " ", data.decode("utf-8", errors="replace"))
    return re.sub(r"\s+", " ", html.unescape(without_tags)).casefold()


async def fetch_file(entry: DownloadFile, fetcher: Fetcher) -> bytes:
    """Try each source in turn until one gives the pinned file."""
    problems: list[str] = []
    for source in entry.sources:
        try:
            data = unpack(await fetcher.fetch(source.url), source)
        except DownloadError as exc:
            problems.append(str(exc))
            continue
        if len(data) > MAX_BYTES:
            problems.append(f"{source.url}: {len(data)} bytes, too big to commit")
        elif entry.sha256 and sha256_of(data) != entry.sha256:
            problems.append(f"{source.url}: not the pinned version (SHA-256 {sha256_of(data)})")
        else:
            return data
    raise DownloadError("; ".join(problems))


def already_there(entry: DownloadFile, target: Path) -> bool:
    if not target.is_file():
        return False
    return entry.sha256 is None or sha256_of(target.read_bytes()) == entry.sha256


async def download_dataset(name: str, dataset: Dataset, folder: Path, fetcher: Fetcher) -> int:
    """Fetch what is missing, record checksums where the files get committed, count failures."""
    failures = 0
    entries = load_downloads(folder)
    for number, entry in enumerate(entries, start=1):
        target = folder / entry.path
        label = f"[{number}/{len(entries)}] {name}/{entry.path}"
        if already_there(entry, target):
            print(f"{label}: already there")
            continue
        try:
            data = await fetch_file(entry, fetcher)
        except DownloadError as exc:
            failures += 1
            print(f"{label}: FAILED: {exc}", file=sys.stderr)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        print(f"{label}: {len(data):,} bytes")
        if entry.expect_text and entry.expect_text.casefold() not in visible_text(data):
            print(f"  check by hand: {entry.expect_text!r} is not in its text", file=sys.stderr)
    if not failures:
        write_checksums(folder, hash_files(folder, skip=ignored_downloads(dataset, folder)))
    return failures


async def download_all(names: list[str], catalog: Catalog, settings: Settings) -> int:
    failures = 0
    async with httpx2.AsyncClient(
        timeout=settings.timeout_seconds, follow_redirects=True
    ) as client:
        fetcher = HttpFetcher(client, settings)
        for name in names:
            folder = dataset_folder(settings.repo_root, name)
            failures += await download_dataset(name, catalog.datasets[name], folder, fetcher)
    return failures


class DownloadCommand(Settings):
    """Download the raw files of the named datasets."""

    names: CliPositionalArg[list[str]] = Field(description="Dataset folder names.")

    def cli_cmd(self) -> None:
        catalog = load_catalog(self.repo_root)
        available = sorted(
            name
            for name, dataset in catalog.datasets.items()
            if dataset.raw_files is not RawFiles.COMMITTED
        )
        if unknown := sorted(set(self.names) - set(available)):
            sys.exit(f"Nothing to download for {', '.join(unknown)}. Try: {', '.join(available)}")
        if failures := asyncio.run(download_all(self.names, catalog, self)):
            sys.exit(f"{failures} file(s) failed. Run the same command again to retry them.")


if __name__ == "__main__":
    CliApp.run(DownloadCommand)
