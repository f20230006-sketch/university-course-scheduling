# MATH F212 development freeze

## Fair comparison on reviewed domains

Both methods start from the same source-section placement domains, fixed blockers, room capacities, permitted whole-pattern shifts and six prospective cohorts. The greedy algorithm tries descending cohort-size thresholds, places the most constrained required component first and chooses the first available option ordered by shift and home-room costs. It commits a complete cohort or discards that attempt. It never changes a previously committed cohort. MILP optimizes assignment jointly and then minimizes the weighted preference cost at the proven student total. The earlier legacy results are kept in method_comparison.csv for history and must not be combined with this experiment.

At demand 450 the comparison is:

| Scope | Method | Placed | Modeled conflicts | CCH | Home lecture matches | Same-room lecture pairs | Unused seats | Total time |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Four courses | Greedy | 180 | 0 | 18/18 | 6 | 4 | 0 | 0.035 s |
| Four courses | MILP, 30 s budget | 180 | 0 | 18/18 | 8 | 9 | 40 | 7.254 s |
| Five courses | Greedy | 120 | 0 | 16/16 | 6 | 7 | 0 | 0.048 s |
| Five courses | MILP, 30 s budget | 120 | 0 | 16/16 | 8 | 12 | 0 | 12.810 s |

The preference objective measures shifts, home-room use and CCH opportunities. It does not directly minimize unused seats or maximize same-room pairs. The four-course result trades 40 unused section seats for better room consistency on the observed schedule. Total time includes domain/model construction, search and export preparation, with the display rounding stored in freeze_fair_comparison.csv. Both algorithms matched at every tested demand. Demand-only MILP runs skip the preference phase.

| Simulated demand | Four placed | Four unallocated | Five placed | Five unallocated |
|---:|---:|---:|---:|---:|
| 60 | 60 | 0 | 60 | 0 |
| 120 | 120 | 0 | 120 | 0 |
| 180 | 180 | 0 | 120 | 60 |
| 240 | 180 | 60 | 120 | 120 |
| 400 | 180 | 220 | 120 | 280 |
| 500 | 180 | 320 | 120 | 380 |
| 1,000 | 180 | 820 | 120 | 880 |

## Bottleneck tests at demand 450

| Hypothetical change, applied individually | Four-course bound | Five-course bound |
|---|---:|---:|
| Reviewed default | 180 | 120 |
| Whole-pattern shift widened from ±3 to ±8 grid periods | 180 | 120 |
| Prospective cohorts increased from 6 to 8 | 180 | 120 |
| Practical rooms can use another lab observed for that same course | 180 | 120 |
| Independent lecture and practical cohorts with equal total headcount | 220 | 120 |

All seat solves above reported optimal with zero gap. No new capacity or faculty availability was introduced. For the four-course case, CS F111 lectures alone have a 260-seat upper bound when other components are dropped. The 180-to-220 gain from decoupling lecture and practical cohorts demonstrates the material effect of joint cohort compatibility. The remaining gap to 260 is not attributable to a single verified constraint. In the five-course case, BITS F110 practicals have a 120-seat isolated bound with room and instructor constraints. The full model reaches that bound. The tested changes do not alter the observed bottleneck.

The split case preserves total lecture/practical headcounts and conflicts within each type of cohort. It does not construct a cross-type student matching, so 220 is a relaxation value and does not provide a student-feasible schedule. CCH is undefined for that case because combined student schedules are unavailable. Every relaxed run is hypothetical and was checked only against its declared relaxation constraints.

## Secondary preference time budgets

All runs fixed the primary seat total before starting phase two. The preference objective and lower bound are the weighted values from HiGHS, where lower is better. Times below are phase-two wall times including constraint conversion. These are individual runs on this workstation.

| Scope | Limit | Incumbent | Lower bound | Gap | Phase time | Status |
|---|---:|---:|---:|---:|---:|---|
| Four | 5 s | 105 | 49 | 53.3% | 5.10 s | Time limit, feasible |
| Four | 30 s | 50 | 50 | 0% | 6.63 s | Optimal |
| Four | 60 s | 50 | 50 | 0% | 6.75 s | Optimal |
| Five | 5 s | 116 | 24 | 79.3% | 5.21 s | Time limit, feasible |
| Five | 30 s | 42 | 42 | 0% | 11.82 s | Optimal |
| Five | 60 s | 42 | 42 | 0% | 11.81 s | Optimal |

## Room reassignment

Both methods used the same 14 HSS sections, unchanged background occupancy, capacity assumptions and simulated counts. With baseline counts, both reduced unused seats from 488 to 278 and moved six sections. With higher enrolment, both reduced unused seats from 308 to 188 and moved four. Exact MILP proved the seat objective and move tie-break for each instance. Greedy took about 0.4 ms per case and the complete MILP room pass about 8–10 ms. At such short durations the measured values are illustrative.

Synthetic counterexample: two simultaneous sections start in Large (60 seats, 25 students) and Medium (30 seats, 15 students). Only the second section fits Small (20 seats). Sequential greedy processes the first while Medium is still occupied. It moves only the second and leaves 40 unused seats. The exact model moves both, allowing the first into the vacated Medium and reducing unused seats to 10. Both assignments were checked for fit, eligibility and overlap.

## Verification and evidence

The final-page legend in the supplied first-semester 2026–27 BITS timetable specifies 50-minute periods every 55 minutes from 07:30. It ends at 15:40 Monday–Thursday and 12:00 Friday. The model uses these endpoints and excludes Friday periods beyond 5. A single unoccupied 50-minute period does not supply a 60-minute CCH. The final assignment validator checks continuous windows against known teacher and cohort busy intervals; the MILP preference uses only representative starts.

The source records are university timetable data. Room capacities, lab suitability inferred from prior use, and lecturer-token interpretation are model assumptions. Student registrations and demand are simulated. The source overlap audit records two apparent MG1 overlap blocks and paired practicals in rooms 302 and 303 with the same instructor token, among other ambiguous published records. See IMPLEMENTATION-AUDIT.md for the complete evidence and scope. Claims of conflict-free schedules apply to selected placements against the modeled fixed occupancy with known records and supported periods. No campus-wide capacity, unknown staff availability or registrar confirmation is inferred.

Independent validation checked 54 exported scenario solutions, including the retained experiments, freeze schedules, relaxations and both room-only datasets. The synthetic case has its own assertions and regression test. Twelve automated tests passed.

## Reproduction

Observed runtime environment: Python 3.13.7, SciPy 1.18.1, NumPy 2.5.5 and Matplotlib 3.10.9. Install via requirements.txt, or use requirements-freeze.txt to reproduce the experiment dependency versions. No network or proprietary solver is needed after installation.

```text
python -m pip install -r requirements-freeze.txt
python final_optimizer.py
python validate_final_results.py
python audit_timetable.py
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

The private source extraction is needed only to regenerate the pseudonymous catalog with audit_timetable.py. Use the included catalog if that private file is unavailable. Run the budget sweep without competing solver jobs. Results on other machines may differ at a time limit. The Word report, PDF and PowerPoint are pending review.
