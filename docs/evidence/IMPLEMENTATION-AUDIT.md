# Integer optimization implementation review

Run order from the project root (Python 3.10 or newer):

```text
python -m pip install -r requirements.txt
python final_optimizer.py
python validate_final_results.py
python audit_timetable.py
python improved_optimizer.py
python improved_optimizer.py --diagnose
python validate_improved.py
python -m unittest -v
python plot_optimization_review.py
```

The private source extraction at datasets/bits/2026-27_sem1/dataset.json is needed only to regenerate the source audit and pseudonymous catalog. The published review catalog is sufficient to rerun the improved model. The new model also uses the existing solver's exported cohort labels and prior non-core benchmark input. Run the old solver once before rerunning the improved model. The other semesters remain separate potential benchmarks.

## Evidence audit

The original run reproduced 180 first-fit seats, 270 fixed-pattern search seats, 36/36 modeled consultation windows and the elective unused-seat reductions of 488 to 278 and 308 to 188. These are historical outputs under the original model. The original validator did not check the chosen core sections against the rest of the university timetable, and three selected biology practical records have compound teacher labels. Anonymized working labels originally treated a literal multi-name label as one resource. The reviewed study uses stricter constraints, so the legacy 270 and reviewed 180 cannot be interpreted as a head-to-head performance difference.

The 1,400 room and 1,411 teacher candidate counts are pairs per period. The audit CSV retains every pair and classifies them. The original candidate generator excluded identical provisional section keys. Consequently, its count cannot estimate same-key continuation rows, and repeated keys are excluded from movable choices in the reviewed model. Exact signatures compare the usable period set, room and normalized instructor tokens. Identical signatures outside the specifically reviewed biology family may be cross-listings or duplicate representations. The other source categories are evidence for review.

For the six residual room pairs, source rows on pages 1, 4 and 14 show two distinct MG1 time blocks with apparent overlap: Monday periods 5–6 between AN F211 and ME F315, and Wednesday periods 1–2 between AUE F314 and a practical listed under both BITS U103 and ME F112. The six residual teacher pairs show Thursday periods 5–6 for paired practical sections 23 and 24 at 302 and 303, repeated under three course prefixes on pages 8, 9 and 11. Treat these as apparent source conflicts pending confirmation of shared teaching or room subdivision. Only the published overlap is verified. This project has no registrar evidence to confirm that the activities operated as separately listed. Out-of-grid Friday records are explicitly identified, excluded from period calculations and remain a data coverage limitation.

The biology records share identical instructor tokens, rooms, occupied periods and components across the specified course-code family. Their exact matches are treated as aliases of controlled offerings, with the assumption documented. Other possible aliases remain as fixed blockers rather than being silently collapsed. Movable sections require a single parsed instructor, a unique section key, a valid room, usable periods and no source flags. No private names are exported. Exact case-normalized instructor tokens provide pseudonyms; spelling variants and shorthand can still cause identity uncertainty outside the reviewed records. Compounds are excluded as movable sections but each parsed member reserves fixed teaching time. Unidentified or unparsed source commitments remain outside the known occupancy.

Real inputs are university class records and period patterns. All seat capacities and lecture/lab suitability proxies are assumptions. All student demand, cohorts, and elective registrations are simulated. No campus capacity claim follows.

## Experimental interpretation

The 450-demand fixed control uses the same reviewed catalog, controlled offerings, cohort policy and fixed background occupancy as the four-course time/room MILP, with choices restricted to published rooms and patterns. Under those constraints, EEE F111 lectures and MATH F113 lectures have no usable fixed placement. The first-fit control, fixed MILP and the restricted bundle search all therefore have zero compatible complete bundles. This does not imply the published university timetable served zero students. Timetable coverage is a controlled simulation with stronger occupancy and data assumptions. Historical 180/270 results are supplied separately for reproducibility, not as an identical-input comparison.

The reviewed four-course seat optimum is 180. The 400/450/500/1000 demand scenarios therefore leave 220/270/320/820 unallocated. Isolated component relaxations show CS F111 lectures are limited to 260 seats even before intersecting the other components. Shared teacher and room occupancy, weekly shift domains and synchronized whole-cohort requirements further reduce the simultaneous feasible total. The expansion adds BITS F110 lecture and practical to each cohort. Its practical alone has a 120-seat bound, which the combined model reaches. This is a five-course sensitivity case rather than a campus-wide model.

The room-101 closure removes that room from the modeled placements. Untouched staff and bookings stay reserved, so it is a placement-domain sensitivity, not a campus-wide closure plan. The weighted case raises the home classroom penalty from 2 to 8 and lowers the shift penalty from 3 to 1. Preference-stage gaps demonstrate that room stability and schedule-change trade-offs remain bounded. Compare their metrics as observed outcomes, not as proven preference optima.

The exact room-only pass evaluates the same 14 HSS lectures and simulated counts as the greedy pass. It proves the same unused-seat totals in both scenarios. It evaluates simultaneous room choices, so it can consider swaps the sequential greedy pass may miss. The unchanged totals certify that this opportunity did not improve the tested seat objective. The +15 scenario raises generated counts before clipping them to the original room capacity, matching historical code.

## Deliverables

- Source audit and every candidate pair: source_collision_summary.json and source_collision_audit.csv.
- Weekly placements, CCHs, case manifests and summary: timetable_experiments.csv and per-case CSV/JSON files.
- Isolated bottleneck bounds: demand_450_component_bounds.csv and expanded_component_bounds.csv.
- Room-only comparison: room_comparison.csv and room_exact_plus_*.csv.
- Independent verification: independent_validation.json.
- Mathematical formulation: FORMULATION.md.
- Plots: demand.png and room_fit.png.

The earlier Word report, report PDF and slides remain untouched pending review. The project has not been submitted.
