"""Fetch raw files that the repo does not hold, one at a time and politely."""

from __future__ import annotations

import asyncio
import html
import io
import re
import sys
import zipfile
from collections.abc import AsyncGenerator, Awaitable, Callable, Iterable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Protocol
from urllib.parse import urlsplit

import httpx2

from rag_source_datasets.catalog import (
    DownloadFile,
    Settings,
    Source,
    load_downloads,
    sha256_of,
)

USER_AGENT = "rag-source-datasets/0.1 (+https://github.com/seanreed1111/rag-source-datasets)"
MAX_BYTES = 95 * 1024 * 1024  # GitHub refuses files over 100 MB
ATTEMPTS = 3
PLACEHOLDER_DOMAIN = "@example.com"  # .env.example, copied but not filled in


class DownloadError(RuntimeError):
    """A file could not be fetched, or was not the file we expected."""


class ContactNeededError(RuntimeError):
    """sec.gov asks who is calling, and nobody has said."""

    def __init__(self) -> None:
        super().__init__(
            "The SEC asks automated clients for a name and email address, and no real one is set. "
            "Agents: ask the person you work for; never invent one or reuse one you found. "
            'Then pass it on the command line (see --help) or set RAG_DATASETS_SEC_CONTACT="Their '
            'Name their@email", in the environment or in a git-ignored .env file.'
        )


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
        if not is_sec(url):
            return USER_AGENT
        contact = self._settings.sec_contact or ""
        if "@" not in contact or contact.endswith(PLACEHOLDER_DOMAIN):
            raise ContactNeededError
        return contact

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


def is_sec(url: str) -> bool:
    host = urlsplit(url).hostname or ""
    return host == "sec.gov" or host.endswith(".sec.gov")


def needs_contact(entries: Iterable[DownloadFile]) -> bool:
    return any(is_sec(source.url) for entry in entries for source in entry.sources)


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


async def download_missing(folder: Path, fetcher: Fetcher) -> int:
    """Fetch the listed files that are not there yet, and count the failures."""
    failures = 0
    entries = load_downloads(folder)
    for number, entry in enumerate(entries, start=1):
        target = folder / entry.path
        label = f"[{number}/{len(entries)}] {folder.name}/{entry.path}"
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
    return failures


@asynccontextmanager
async def http_fetcher(settings: Settings) -> AsyncGenerator[HttpFetcher]:
    async with httpx2.AsyncClient(
        timeout=settings.timeout_seconds, follow_redirects=True
    ) as client:
        yield HttpFetcher(client, settings)
