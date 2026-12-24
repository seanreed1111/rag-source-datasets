"""The repo's own promises: the index is complete, and a damaged file is noticed."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from dataset_catalog import (
    REPO_ROOT,
    DownloadFile,
    RawFiles,
    Source,
    hash_files,
    load_catalog,
    load_downloads,
    write_checksums,
)
from verify_datasets import check_dataset

CATALOG = load_catalog(REPO_ROOT)
README = (REPO_ROOT / "README.md").read_text("utf-8")


@pytest.mark.parametrize("name", CATALOG.datasets)
def test_readme_table_agrees_with_the_catalog(name: str):
    dataset = CATALOG.datasets[name]
    row = next(line for line in README.splitlines() if line.startswith(f"| [{name}](datasets/"))
    assert dataset.contents in row
    assert dataset.difficulty.capitalize() in row
    assert row.endswith("| Yes |") == (dataset.raw_files is RawFiles.COMMITTED)


@pytest.mark.parametrize("name", CATALOG.datasets)
def test_injection_locations_name_real_files(name: str):
    folder = REPO_ROOT / "datasets" / name
    for location in CATALOG.datasets[name].prompt_injections:
        assert (folder / location.split(",")[0]).is_file()


@pytest.mark.parametrize("name", CATALOG.datasets)
def test_whatever_is_not_committed_has_a_download_list(name: str):
    downloads = load_downloads(REPO_ROOT / "datasets" / name)
    assert bool(downloads) == (CATALOG.datasets[name].raw_files is not RawFiles.COMMITTED)
    assert len({entry.path for entry in downloads}) == len(downloads)


@pytest.mark.parametrize("path", ["/etc/passwd", "raw/../../README.md", "evals/a.json"])
def test_a_download_cannot_leave_the_raw_folder(path: str):
    with pytest.raises(ValidationError):
        DownloadFile(path=path, title="x", sources=(Source(url="https://example.com"),))


@pytest.fixture
def small_dataset(tmp_path: Path) -> Path:
    for name in ("README.md", "SOURCE.md", "raw/a.txt", "evals/b.txt"):
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(name)
    write_checksums(tmp_path, hash_files(tmp_path))
    return tmp_path


def problems_in(folder: Path) -> list[str]:
    committed = next(d for d in CATALOG.datasets.values() if d.raw_files is RawFiles.COMMITTED)
    return check_dataset(committed, folder)[0]


def test_an_untouched_dataset_has_no_problems(small_dataset: Path):
    assert problems_in(small_dataset) == []


def test_changed_missing_and_extra_files_are_reported(small_dataset: Path):
    (small_dataset / "raw/a.txt").write_text("edited")
    (small_dataset / "evals/b.txt").unlink()
    (small_dataset / "raw/c.txt").write_text("new")
    assert problems_in(small_dataset) == [
        "evals/b.txt: missing",
        "raw/a.txt: changed",
        "raw/c.txt: not in checksums.sha256",
    ]
