"""The downloader, with no network: a fake fetcher, or a fake transport under the real one."""

import io
import zipfile
from pathlib import Path

import httpx2
import pytest

from rag_source_datasets.catalog import (
    DownloadFile,
    Settings,
    Source,
    sha256_of,
)
from rag_source_datasets.download import (
    ContactNeededError,
    DownloadError,
    HttpFetcher,
    download_missing,
    fetch_file,
    unpack,
    visible_text,
)

NEWEST = "https://labels.example/newest.xml"
ARCHIVE = "https://labels.example/pinned.zip"


class FakeFetcher:
    def __init__(self, responses: dict[str, bytes]) -> None:
        self.responses = responses
        self.asked: list[str] = []

    async def fetch(self, url: str) -> bytes:
        self.asked.append(url)
        if url not in self.responses:
            raise DownloadError(f"{url}: HTTP 404")
        return self.responses[url]


def zip_of(**members: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in members.items():
            archive.writestr(name.replace("_", "."), text)
    return buffer.getvalue()


def fetcher_with(handler, **settings) -> tuple[HttpFetcher, list[float]]:
    pauses: list[float] = []

    async def record_pause(seconds: float) -> None:
        pauses.append(seconds)

    client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
    return HttpFetcher(client, Settings(_env_file=None, **settings), record_pause), pauses


async def test_falls_back_to_the_archive_when_the_newest_version_has_moved_on():
    entry = DownloadFile(
        path="raw/eliquis.xml",
        title="Eliquis",
        sha256=sha256_of(b"pinned"),
        sources=(Source(url=NEWEST), Source(url=ARCHIVE, zip_member_suffix=".xml")),
    )
    fetcher = FakeFetcher({NEWEST: b"newer", ARCHIVE: zip_of(label_xml="pinned", photo_jpg="x")})

    assert await fetch_file(entry, fetcher) == b"pinned"
    assert fetcher.asked == [NEWEST, ARCHIVE]


async def test_refuses_a_file_that_is_not_the_pinned_one():
    entry = DownloadFile(
        path="raw/a.xml", title="A", sha256=sha256_of(b"pinned"), sources=(Source(url=NEWEST),)
    )
    with pytest.raises(DownloadError, match="not the pinned version"):
        await fetch_file(entry, FakeFetcher({NEWEST: b"something else"}))


@pytest.mark.parametrize("data", [b"not a zip", zip_of(a_xml="1", b_xml="2"), zip_of(a_jpg="1")])
def test_unpack_wants_exactly_one_matching_member(data: bytes):
    with pytest.raises(DownloadError):
        unpack(data, Source(url=ARCHIVE, zip_member_suffix=".xml"))


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    (tmp_path / "downloads.toml").write_text(
        f'[[files]]\npath = "raw/a.htm"\ntitle = "A"\nsources = [{{ url = "{NEWEST}" }}]\n'
    )
    return tmp_path


async def test_a_second_run_downloads_nothing(folder: Path):
    fetcher = FakeFetcher({NEWEST: b"first"})
    assert await download_missing(folder, fetcher) == 0
    assert (folder / "raw/a.htm").read_bytes() == b"first"
    assert await download_missing(folder, fetcher) == 0
    assert fetcher.asked == [NEWEST]


async def test_a_failed_file_is_counted_and_not_written(folder: Path):
    assert await download_missing(folder, FakeFetcher({})) == 1
    assert not (folder / "raw/a.htm").exists()


async def test_retries_a_busy_server_with_growing_pauses():
    answers = iter([429, 503, 200])
    fetcher, pauses = fetcher_with(
        lambda request: httpx2.Response(next(answers), content=b"ok"), seconds_between_requests=1
    )
    assert await fetcher.fetch(NEWEST) == b"ok"
    assert pauses == [1, 4, 16]


async def test_does_not_retry_a_missing_file():
    fetcher, pauses = fetcher_with(lambda request: httpx2.Response(404))
    with pytest.raises(DownloadError, match="HTTP 404"):
        await fetcher.fetch(NEWEST)
    assert len(pauses) == 1


async def test_tells_the_sec_who_is_asking_and_nobody_else():
    seen: dict[str, str] = {}

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen[request.url.host] = request.headers["User-Agent"]
        return httpx2.Response(200)

    fetcher, _ = fetcher_with(handler, sec_contact="Test test@company.example")
    for host in ("www.sec.gov", "labels.example", "notsec.gov"):
        await fetcher.fetch(f"https://{host}/file")

    assert seen["www.sec.gov"] == "Test test@company.example"
    assert "test@company.example" not in seen["labels.example"] + seen["notsec.gov"]


@pytest.mark.parametrize("contact", [None, "", "no email", "Your Name you@example.com"])
async def test_asks_for_a_contact_before_calling_the_sec(contact: str | None):
    fetcher, pauses = fetcher_with(lambda request: httpx2.Response(200), sec_contact=contact)
    with pytest.raises(ContactNeededError, match="ask the person you work for"):
        await fetcher.fetch("https://www.sec.gov/file")
    assert not pauses


def test_visible_text_ignores_tags_entities_and_case():
    page = b"<p>TERM&nbsp;LOAN\n<b>Credit</b> Agreement</p>"
    assert "term loan credit agreement" in visible_text(page)
