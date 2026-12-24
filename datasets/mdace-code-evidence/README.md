# MDACE medical coding evidence

Annotations by professional medical coders on 302 inpatient and 52 physician-billing charts from MIMIC-III, a research database of de-identified hospital records. Each annotation gives a code and the start and end position of the text that supports it, in ICD-9 and ICD-10 versions.

**The chart text is not here and must never be added.** It needs credentialed access and a data use agreement from [PhysioNet](https://physionet.org/content/mimiciii/1.4/). Without it, these files show the format and the codes, but not the evidence itself.

**Kind:** real. **Difficulty:** hard. **Licence:** MIT, per the paper.

## Files

`Inpatient/` and `Profee/` hold one JSON file per chart and code version. `splits/` lists the admission IDs for training, validation and test.

## Test questions

The annotations are themselves the answers. There is no `eval_cases.jsonl`, because the input would be the hospital notes, which can't be shared.

## What's easy

- Small, regular JSON files.

## What's hard

- **Useless for retrieval on its own.** You need MIMIC-III to see the text.
- **Models trained with MIMIC-III inherit its limits,** including non-commercial use.

## Used in

- [icd10-codes](https://github.com/seanreed1111/icd10-codes)
