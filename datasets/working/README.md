# Anonymized working dataset

Current authority: PROJECT_RULES.md at the repository root. Latest correction: unidentified first-floor rooms use 30, not 20. Student generation is authorized but not implemented yet. Older dated notes below are historical.

## Current rules - 17 November update

The capacity, teacher and CCH rules below supersede older descriptions later in this document. First-floor default is 20; 101/105/165 are 60; unidentified additional large rooms remain flagged. Third-floor assumption is 60-70, using 60 conservatively, except 334=100 and 332=50. 219A=10 and 219B=20 remain. Lab default 45 is superseded by 60; lab suitability still needs identification. section_capacity_assumed follows the current assigned room and is not actual enrolment. One teacher per section is the model; multi-name source labels need correction, not co-teaching. Teacher free time is derived from teaching assignments. CCH is optional for tagged eligible core sections, can overlap other CCHs of the same teacher, and must avoid teacher/student teaching commitments. See MOM-2026-11-17.md for the authoritative clarification. The remaining paragraphs document the original extraction and earlier assumptions, not the current capacity policy.

Generated with `python prepare_working_data.py`. Meeting decisions are recorded in MOM-2026-11-16.md at the project root.

Each semester has one teacher_weekly_timetable.csv: teacher label ID, course code and source ID, component (L/P/T), section, room, weekday, period, start/end. Rows describe 50-minute occupied teaching periods. No new meeting-scheduling requirement is introduced.

Names and raw source text are excluded. IDs represent case-normalized source instructor labels, not verified individual people. A co-teaching label has one ID until its members are reconciled. Spelling aliases may have separate IDs. IDs are deterministic for this input collection but may change if labels are added. Timetables themselves can permit re-identification when compared with public source PDFs; these are pseudonymous outputs, not a guarantee of irreversible anonymity.

sections.csv preserves source row references for reconciliation. Invalid/ambiguous room strings become blank. No student assignments are fabricated. Fill student_assignments_template.csv using anonymous student IDs; join record_id to sections and the weekly timetable for room/time. Each student may need separate lecture and practical selections. Section continuation rows require reconciliation before treating record_id as a selectable section.

room_capacity_assumptions.csv contains MOM assumptions, with capacity_verified=False. Default 60 is not a measured value. 219A=10, 219B=20, 334=100, 332=50; 333/335/336 use 60 with assumed upper bound 70. Some unidentified first-floor rooms may have capacity 20: they are flagged but retain default 60 pending identification. Generic lab capacity 45 is recorded separately in lab_capacity_policy.csv and is not applied to arbitrary rooms. Room type and equipment remain unknown. Fill room_availability_template.csv with actual lab/room restrictions; absence of a row does not establish availability.

candidate_conflicts.csv reports simultaneous resource use by different provisional section keys. These are candidates, not verified conflicts: cross-listed offerings, source extraction problems and unresolved co-teaching can cause false positives or missed teacher conflicts. Student/course clashes cannot be checked without registrations. Parallel sections of one course are permitted when resources and student assignments allow them.

Earlier datasets/bits and BITS-Timetable-Dataset.zip contain source teacher names. Only share the newly generated BITS-Working-Dataset-Anonymized.zip when name-free outputs are required. The earlier synthetic optimizer/report have not been updated to this dataset or validated against the meeting requirements.
