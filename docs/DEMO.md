# Demonstration and reproduction

## Setup

Use Python 3.13 for the pinned environment used in the freeze experiments. From the repository root, create or activate an isolated environment if desired, then run:

```console
python -m pip install -r requirements-freeze.txt
python -m unittest -v
python validate_final_results.py
python validate_improved.py
```

The required inputs come with the checkout:

| Input | Purpose |
|---|---|
| `docs/evidence/catalog.json` | Audited pseudonymous section catalog, occupancy and teacher tokens |
| `datasets/working/2026-27_sem1/` | Extracted working timetable, source-clash candidates and assumed room capacities |
| `final-project/results/` | Historical solver outputs, including cohort seed and elective reassignment inputs |
| `data.json` | Six-course teaching prototype used by the regression suite |

No private source files are required. `audit_timetable.py`, `extract_timetables.py` and `prepare_working_data.py` document source preparation and are optional. Rebuilding the catalog with `audit_timetable.py` requires the local private source extraction. The included catalog is the reviewed input for this release.

## Live demo

1. Open [the fair comparison](evidence/freeze_fair_comparison.csv). Explain that both methods share domains and place the same number of students. Show how the MILP improves the count of same-room lecture pairs.
2. Open [the sample timetable](evidence/freeze_four_30s_placements.csv) and [its CCH windows](evidence/freeze_four_30s_cch.csv). Teaching patterns retain weekdays and relative periods. One shift applies to the entire source section.
3. Show the [demand graph](evidence/freeze_demand.png) and [solver-budget graph](evidence/freeze_preference_budgets.png). Distinguish hypothetical relaxations from student-feasible schedules.
4. Open [the synthetic room-swap case](evidence/freeze_synthetic_room.csv). Show why moving the second elective first makes its old room available to the first.
5. Run `python validate_improved.py` to check the saved exports.

## Full reproduction

Run this sequence in a fresh checkout to preserve the accepted evidence snapshot in your main working copy. Preference-stage incumbents and wall times can differ by machine or when a time limit is reached.

```console
python final_optimizer.py
python validate_final_results.py
python improved_optimizer.py
python improved_optimizer.py --diagnose
python freeze_experiments.py --set budgets --primary 12 --budgets 5 30 60
python freeze_experiments.py --set sensitivity --primary 12
python freeze_room.py --seconds 10
python validate_improved.py
python -m unittest -v
python plot_optimization_review.py
python plot_freeze.py
```

The default preference budget is 30 seconds. The explicit 5/30/60-second sweep retains the experimental protocol. No university portal or remote write is part of reproduction.
