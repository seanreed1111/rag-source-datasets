"""Download the raw files that this repo does not hold, into this clone.

    uv run scripts/download_datasets.py quantum-term-loan

Files that are already there with the right checksum are left alone, so a run can be repeated.
From another project, use `rag-data fetch` instead (see AGENTS.md).

Exit codes: 0 done, 1 a file failed, 2 wrong arguments, 3 a contact for the SEC is needed.
"""

from __future__ import annotations

import asyncio
import sys

from pydantic import Field
from pydantic_settings import CliApp, CliPositionalArg

from rag_source_datasets.catalog import (
    Catalog,
    RawFiles,
    Settings,
    dataset_folder,
    hash_files,
    ignored_downloads,
    load_catalog,
    write_checksums,
)
from rag_source_datasets.download import ContactNeededError, download_missing, http_fetcher


async def download_all(names: list[str], catalog: Catalog, settings: Settings) -> int:
    failures = 0
    async with http_fetcher(settings) as fetcher:
        for name in names:
            folder = dataset_folder(settings.repo_root, name)
            failed = await download_missing(folder, fetcher)
            failures += failed
            if not failed:
                ignored = ignored_downloads(catalog.datasets[name], folder)
                write_checksums(folder, hash_files(folder, skip=ignored))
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
            print(f"Nothing to download for {', '.join(unknown)}.", file=sys.stderr)
            print(f"Try: {', '.join(available)}", file=sys.stderr)
            sys.exit(2)
        try:
            failures = asyncio.run(download_all(self.names, catalog, self))
        except ContactNeededError as exc:
            print(exc, file=sys.stderr)
            sys.exit(3)
        if failures:
            sys.exit(f"{failures} file(s) failed. Run the same command again to retry them.")


if __name__ == "__main__":
    CliApp.run(DownloadCommand)
