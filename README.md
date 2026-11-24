# University Course Scheduling

MATH F212 Optimization project using university timetable data, assumed room capacities and (planned) simulated student cohorts.

**Work in progress:** data extraction and pseudonymous working tables are available. The current optimizer solves only a six-course synthetic example. It does not yet implement the full university problem, generated cohorts or CCH.

## Current scope

See [PROJECT_RULES.md](PROJECT_RULES.md) for the agreed rules and [TASKS.md](TASKS.md) for the remaining work split between two people. Dated MOM files document earlier decisions; the current rules take precedence.

## Run the existing prototype

Requires Python 3.10 or newer; no external solver dependency.

```console
python scheduler.py
python -m unittest -v
```

The toy model compares a chronological baseline with exact branch-and-bound. Its results must not be presented as results for the university dataset.

## Dataset

`datasets/working/` contains separate semester tables of anonymous teacher labels, course/section assignments, rooms and occupied periods. Capacity fields are explicit assumptions. Source extraction ambiguities and cross-listed offerings still need review. Teacher labels are not yet reconciled individual identities.

Original PDFs, source extractions, and old ZIPs containing teacher names are intentionally excluded from Git. Published schedules can still permit re-identification by comparison with source documents; the working data is pseudonymous.

To reproduce extraction locally, install requirements, provide the original PDFs at the paths configured in `extract_timetables.py`, then run:

```console
python extract_timetables.py
python prepare_working_data.py
```

Source PDFs are not supplied by this repository. `build_report.py` only rebuilds the old prototype report when its local REPORT.md is available; that report is not the final project report and is excluded from Git.

## Planned final outputs

A validated larger dataset, reproducible student simulation, full optimization model, baseline and what-if comparisons, final report, presentation and demo. See the task checklist for completion criteria.
