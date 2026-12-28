# How the 761 clinical search questions were built

Two datasets in this repo combine into a search test: type the official name of a diagnosis, and see whether the search finds the clinical reports that carry its code. A script made the questions. Nobody wrote them by hand.

This page shows how they are made, how to rebuild them, and what a score on them does and doesn't tell you. **Read [the limits](#what-the-right-answers-dont-tell-you) before you trust a score.**

- [At a glance](#at-a-glance)
- [What one question looks like](#what-one-question-looks-like)
- [How they are made, step by step](#how-they-are-made-step-by-step)
- [Rebuild them](#rebuild-them)
- [What the right answers don't tell you](#what-the-right-answers-dont-tell-you)
- [If you use them](#if-you-use-them)
- [Related pages](#related-pages)

## At a glance

| | |
|---|---|
| Questions | 761: 371 for tuning, 390 held out |
| What gets searched | 1,000 clinical reports in English, from [codiesp-clinical-cases](../datasets/codiesp-clinical-cases/) |
| Where the wording comes from | The April 2026 US code descriptions, from [icd10-cm-code-tables](../datasets/icd10-cm-code-tables/) |
| Where the right answers come from | The diagnosis codes that professional coders gave each report |
| Right answers per question | 3 to 219 reports, median 6 |
| In `eval_cases.jsonl`? | **No.** Rebuild them with [the script below](#rebuild-them) |

They are not the 1,000 test cases that [codiesp-clinical-cases](../datasets/codiesp-clinical-cases/) already has. Those go the other way: here is a report, name its codes.

## What one question looks like

ICD-10 is a standard list that gives every diagnosis a short code. `A48.1` is the code for Legionnaires' disease, a kind of pneumonia. Five of the 1,000 reports carry it. That makes one question:

| Part | Value |
|---|---|
| Code | `A48.1` |
| Question | `Legionnaires' disease` |
| Right answers | The 5 reports with that code, such as `S0210-56912009000900008-1` |
| Half | Held out |

A search engine gets the question and returns a ranked list of reports. The more of those five near the top, the better the score.

## How they are made, step by step

```mermaid
flowchart TD
    A["1,000 reports with diagnosis codes<br/>2,557 different codes"] --> B["Keep codes on 3 or more reports<br/>821 codes"]
    T["US code table, April 2026"] --> C
    B --> C["Look up each code's description<br/>761 found, 60 not"]
    C --> D["Question = the description<br/>Right answers = the reports with that code"]
    D --> E["371 questions for tuning"]
    D --> F["390 questions held out"]
```

1. **Collect the codes.** The files `trainD.tsv`, `devD.tsv` and `testD.tsv` have one line per report and code. All three are used together, so CodiEsp's own train, dev and test split plays no part here. That gives 2,557 different codes.
2. **Write the codes one way.** CodiEsp has `a48.1` where the US table has `A481`. Uppercase without the dot matches both.
3. **Keep codes on at least 3 reports.** 821 are left. With only one or two right answers, a question is nearly all or nothing, and its score says little.
4. **Look up the description.** 761 codes are in the US table. That exact text is the question, word for word.
5. **Drop the other 60.** The table lists only complete codes, and for 58 of the 60 it has only longer, more specific ones. Cough is `R05` in CodiEsp but `R05.1` to `R05.9` in the table. This removes some very common complaints: headache (`R51`, 56 reports), low back pain (`M54.5`, 42) and cough (33).
6. **Mark the right answers.** They are all reports with that code. Together the questions have 8,477 right answers, spread over 984 of the 1,000 reports. The other 16 stay in the search as wrong answers.
7. **Split the questions in two.** Use one half to choose settings and the other to check them, so that the check uses questions the settings weren't fitted to. The half depends on whether a checksum (CRC32) of the code is even or odd, so it is the same on every computer and every run. Only the questions are split. All 1,000 reports are searched both times.

## Rebuild them

You need [uv](https://docs.astral.sh/uv/) and Git. On Windows, run this in WSL. First fetch the two datasets into your project:

```bash
COMMIT=$(git ls-remote https://github.com/seanreed1111/rag-source-datasets refs/heads/main | cut -f1)
RAG_DATA="git+https://github.com/seanreed1111/rag-source-datasets@$COMMIT"
uvx --from "$RAG_DATA" rag-data fetch codiesp-clinical-cases --to data/rag
uvx --from "$RAG_DATA" rag-data fetch icd10-cm-code-tables --to data/rag
```

Save this as `build_clinical_search_questions.py`. It needs no packages, and was tested with Python 3.13:

```python
import csv
import json
import statistics
import zlib
from collections import defaultdict
from pathlib import Path

DATASETS = Path("data/rag")  # in a clone of rag-source-datasets: Path("datasets")
MIN_REPORTS = 3

CASES = DATASETS / "codiesp-clinical-cases/raw/final_dataset_v4_to_publish"
TABLE = DATASETS / "icd10-cm-code-tables/derived/icd10cm-codes-April-1-2026.csv"

# Steps 1 and 2: which reports carry each code, with a48.1 written as A481
reports_with = defaultdict(set)
for split in ("train", "dev", "test"):
    for line in (CASES / split / f"{split}D.tsv").read_text("utf-8").splitlines():
        report, code = line.split("\t")
        reports_with[code.upper().replace(".", "")].add(report)

with TABLE.open(encoding="utf-8", newline="") as file:
    descriptions = {row["ICD10-CM-CODE"]: row["description"] for row in csv.DictReader(file)}

# Steps 3 to 7
frequent = {code for code, reports in reports_with.items() if len(reports) >= MIN_REPORTS}
questions = [
    {
        "code": code,
        "question": descriptions[code],
        "right_answers": sorted(reports_with[code]),
        "half": "tuning" if zlib.crc32(code.encode()) % 2 == 0 else "held-out",
    }
    for code in sorted(frequent & descriptions.keys())
]

with Path("clinical_search_questions.jsonl").open("w", encoding="utf-8") as file:
    file.writelines(json.dumps(question) + "\n" for question in questions)

sizes = [len(question["right_answers"]) for question in questions]
tuning = sum(question["half"] == "tuning" for question in questions)
print(f"{len(reports_with)} codes, {len(frequent)} on {MIN_REPORTS} or more reports")
print(f"{len(questions)} questions: {tuning} tuning, {len(questions) - tuning} held out")
print(f"Right answers: {min(sizes)} to {max(sizes)}, median {statistics.median(sizes)}")
```

`python3 build_clinical_search_questions.py` writes one question per line and prints:

```text
2557 codes, 821 on 3 or more reports
761 questions: 371 tuning, 390 held out
Right answers: 3 to 219, median 6
```

A right answer such as `S0210-56912009000900008-1` is a file name. Its English text is in `text_files_en/` of the `train`, `dev` or `test` folder, with `.txt` after it.

## What the right answers don't tell you

### A code can mean "tested for", not "has it"

The coders marked conditions a report mentions, also when it rules them out. The example above is one of these: **none of the five "right" reports for Legionnaires' disease diagnoses it.** All five say that a test for Legionella, the bacterium behind it, came back negative.

This is not rare. A rough pattern search of the Spanish text flagged 747 of the 8,477 right answers as ruled out. Of 25 flagged ones checked by reading the sentence, 20 really were. So read a right answer as "the report mentions this", never as "the patient has this".

### A report without the code counts as wrong

That holds even if the report plainly mentions the condition. For the question "Pain, unspecified", 207 reports contain the word "pain" but don't carry its code, `R52`. Many kinds of pain have a code of their own. A search that returns one of these reports loses points for a reasonable result.

### The translation loses words

The coders read the Spanish text. The English is a machine translation, and what it drops can't be found. All five Spanish reports for `A48.1` name Legionella. Only two of the English ones still do.

### Nobody would type these questions

They are entries from a code table, not searches by a person.

- **Table words.** "Unspecified" is in 317 of the 761 questions and in 2 of the 1,000 reports. A keyword search gives such a rare word a lot of weight, although it says nothing about the condition. [What that does to a score](#one-word-can-decide-a-score) is measured below.
- **Formal words.** The question for kidney stones is "Calculus of kidney". None of its 23 right reports contains the word "calculus".

### One word can decide a score

BM25 is a standard formula for ranking by keywords, with two settings you can tune. Here they were picked on the tuning half. The table shows how often a right report came first for the 390 held-out questions:

| Wording of the questions | Default settings | Tuned settings |
|---|---|---|
| Official | 35.1% | 42.8% |
| "Unspecified" removed | 47.9% | 49.0% |

With the official wording, tuning looks like a clear win. But removing one word helps more than tuning does, and after that tuning adds at most a small gain. How sure that gain is depends on how the questions are split. The 1 point here could be chance. In a stricter split that kept related codes in the same half, it was 2.6 points and just clear of chance.

Measured with the bm25s library, version 0.3.17. The check on this word was added after seeing which questions changed, not planned beforehand.

### The two halves are not fully independent

Closely related codes can land on both sides. "Generalized abdominal pain" (`R10.84`) is a tuning question and "Unspecified abdominal pain" (`R10.9`) is held out. The first three characters of a code name its family. The questions come from 436 families, and 85 of them are in both halves, with 320 questions between them. A gain on the held-out half can therefore look a little better than it would on truly new questions. That isn't what made tuning look good above: with the official wording, it still helped in all 200 random splits that kept each family together.

For a stricter check, keep each family together: in the script, replace `code.encode()` with `code[:3].encode()`. That gives 380 tuning and 381 held-out questions.

## If you use them

- ✅ **Compare two search setups on the same questions.** That is what they are good for.
- ✅ **Read some of the failures** before you change a setting. [One odd word](#one-word-can-decide-a-score) can cause dozens of them.
- ✅ **Report the commit** you fetched and which half a score comes from.
- ❌ **Don't read a score as "how well search works for doctors".** These aren't their questions, and the right answers aren't diagnoses.
- ❌ **Don't choose settings on the held-out half.** Then nothing is left to check them with.
- ❌ **Don't publish the list without credit.** The right answers are CodiEsp's work under CC BY 4.0. The credit line is in [its SOURCE.md](../datasets/codiesp-clinical-cases/SOURCE.md).

## Related pages

- [codiesp-clinical-cases](../datasets/codiesp-clinical-cases/): the reports, the codes and the 1,000 existing test cases
- [icd10-cm-code-tables](../datasets/icd10-cm-code-tables/): the descriptions, and what makes them hard to search
- [The shape of an eval case](eval-case-format.md): the format of the questions that can be loaded directly
