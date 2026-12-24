"""Fill in llms_txt_template.md: llms.txt, a map for an agent that has nothing but its URL.

It follows https://llmstxt.org/: one H1, a quoted summary, details, then H2 sections that are only
lists of links. Details may use H3 headings, but not H2.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from rag_source_datasets.fetch import REPO_URL

RAW_URL = REPO_URL.replace("github.com", "raw.githubusercontent.com")
TEMPLATE = Path(__file__).with_name("llms_txt_template.md")
HOW_TO_GET = {
    "in the repo": "stored here",
    "download, then may be committed here": "download",
    "download, never commit": "download, do not republish",
}


def megabytes(size: int) -> str:
    return f"{size / 1e6:.1f} MB" if size >= 100_000 else f"{max(1, round(size / 1e3))} KB"


def size_of(entry: dict) -> str:
    raw = entry["raw"]
    if not raw["files_to_download"]:
        return f"{raw['files_in_repo']} files, {megabytes(raw['bytes_in_repo'])}"
    plural = "s" if raw["files_to_download"] > 1 else ""
    known = f", {entry['download_mb']} MB" if entry["download_mb"] else ""
    return f"{raw['files_to_download']} file{plural} to download{known}"


def counts(times: dict[str, int]) -> str:
    return ", ".join(f"{name} {number:,}" for name, number in times.items())


def dataset_line(name: str, entry: dict) -> str:
    questions = entry["eval_cases"]["count"]
    other_tags = [tag for tag in entry["tags"] if tag not in entry["eval_cases"]["skills"]]
    parts = [
        entry["contents"],
        f"{'Real' if entry['kind'] == 'real' else 'Made-up'} data, "
        f"difficulty: {entry['difficulty']}, {'/'.join(entry['formats'])}, {size_of(entry)}",
        f"**{HOW_TO_GET[entry['raw']['status']]}**",
        f"{questions:,} test questions ({counts(entry['eval_cases']['skills'])})"
        if questions
        else "0 test questions in the common format",
        f"Reuse: {entry['reuse']}",
        f"Tags: {', '.join(other_tags)}",
    ]
    if entry["start_with"]:
        parts.insert(1, f"Start with {entry['start_with']}")
    if entry["prompt_injections"]:
        parts.append(f"Planted attacks: {'; '.join(entry['prompt_injections'])}")
    readme = f"{RAW_URL}/main/{entry['paths']['readme']}"
    return f"- [{name}]({readme}): {'. '.join(parts)}."


def llms_txt(entries: dict[str, dict]) -> str:
    skills: Counter[str] = Counter()
    for entry in entries.values():
        skills.update(entry["eval_cases"]["skills"])
    values = {
        "repo": REPO_URL,
        "raw": RAW_URL,
        "dataset_count": str(len(entries)),
        "case_count": f"{sum(entry['eval_cases']['count'] for entry in entries.values()):,}",
        "skills": ", ".join(f"`{name}` {times:,}" for name, times in skills.most_common()),
        "datasets": "\n".join(dataset_line(name, entry) for name, entry in entries.items()),
    }
    text = TEMPLATE.read_text("utf-8")
    for key, value in values.items():
        text = text.replace(f"{{{{{key}}}}}", value)
    return text
