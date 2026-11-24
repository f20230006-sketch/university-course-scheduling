# Remaining project tasks

Current status: real timetable extraction and pseudonymous working tables exist. Only the six-course synthetic optimizer is implemented. No full-scale optimization results exist yet.

## Person 1 - Data and model

- [ ] Review extraction flags, repeated section rows and cross-listed courses; establish unique class identities.
- [ ] Reconcile teacher aliases and multi-name source text into one anonymous teacher per section.
- [ ] Identify lab rooms provisionally from practical allocations; document ambiguous/shared use.
- [ ] Define provisional core-course bundles and core/elective tags from the supplied timetable; label inferred classifications as assumptions.
- [ ] Generate reproducible, explicitly simulated students in shared core-course cohorts. Retain cohort membership across sections of common courses; document population sizes and generation seed.
- [ ] Write final mathematical model: student section assignment, room capacities, resource conflicts, section consistency, preferred classroom stability and optional CCH.

## Person 2 - Solver and experiments

- [ ] Implement a solver suitable for the full dataset; preserve the existing small solver as a teaching prototype.
- [ ] Enforce student, teacher and room/time nonoverlap, suitable lab allocation and room-dependent section capacities.
- [ ] Keep shared core-course cohorts together across sections; prefer the same classroom across their lecture courses.
- [ ] Derive teacher free time from all assigned teaching commitments; no separate external availability input is required.
- [ ] Optionally assign a continuous 60-minute CCH per core section when all its students and instructor are free. No classroom needed; CCHs may overlap other CCHs for the same teacher; absence is allowed.
- [ ] Add independent solution validation, baseline comparison, runtime/quality reporting and capacity/enrolment what-if experiments.
- [ ] Implement the post-registration room reassignment pass for electives and other non-core sections. Compare unused seats and rooms freed against the original assignments, and verify that core rooms stay fixed and no capacity, suitability or room/time violations are introduced. Use labelled simulated final counts for experiments until actual counts are available.

## Together

- [ ] Review inferred inputs; distinguish real timetable data, assumed capacities and simulated student data.
- [ ] Run reproducible experiments for small, medium and full instances without claiming unproved optimality.
- [ ] Replace the old prototype report and create an actual slide deck and demo.
- [ ] Review anonymization and package only approved outputs for submission.

No further user answers block this work. Uncertain classifications can proceed as documented provisional assumptions.
