# Formulation implemented by improved_optimizer.py

## Model scope and domains

The fixed background consists of the recorded sections outside the four controlled core course-component pools, or outside the five pools for the expanded case. Exact aliases of controlled biology offerings are removed with their originals. Unselected controlled source alternatives are left inactive in the scenario. For each of six prospective cohort groups g and each required lecture/practical k, target (g,k) has a domain of source-section placements. No new weekly meetings are created. A placement o uses one reviewed source section s(o), its preserved instructor i(o), one room r(o), and its original list of occupied weekday/period pairs shifted together by a single integer delta in [-3,3]. Changes of weekdays, relative gaps, duration and instructor are prohibited.

Lecture alternatives are rooms observed in clean lecture records and not in any practical record, plus the section's original lecture room. A practical is restricted to its observed lab. Remove alternatives outside the published period grid, in the closed room, or where any period intersects fixed room or known instructor occupancy. The fixed control restricts the domain to delta=0 and each original room.

## Variables and hard constraints

- x_o in {0,1} selects placement o.
- a_g in {0,1} activates cohort g. n_g in {0,...,D} is its simulated size.
- Sum of x_o for target (g,k) = a_g, for every target.
- n_g >= a_g. For each target (g,k), n_g <= sum of C[r(o)] * x_o over its domain. Thus inactive cohorts carry no students, and every required component can seat the same active cohort.
- Sum of n_g <= D.
- For each source section, sum of its x_o <= 1.
- For each cohort-period, instructor-period and room-period, sum of the relevant x_o <= 1. Fixed blockages are enforced when constructing placement domains.

The primary MILP maximizes total placed students, N = sum of n_g. HiGHS minimizes -N. If it returns an incumbent, fix N at that incumbent for the second stage. Record solver status, incumbent, dual bound and relative gap. The reported zero seat gap applies only to these domains. preference_gap is HiGHS' relative gap on the signed weighted objective and should not be compared directly as a percent difference in classroom consistency.

## Preferences and consultation

Let h_g be a reference lecture room for cohort g, chosen by modal lecture room in the historical schedule seed. Placement costs are w_shift * abs(delta) plus w_home for a lecture in a different room. Shared classrooms are therefore encouraged through a fixed home reference. The independent output metric counts actual same-room lecture pairs within each cohort.

Let c_(g,k,i,d,a) be binary for a possible one-hour consultation starting at a, on day d, with that target's instructor i. The second-stage preference model checks representative starts (minutes after midnight 450, 555, 665, 775 and 885), subject to the published day end. Remove windows overlapping fixed teaching by i. A window implies a placement with instructor i, and at most one is rewarded per target. For every overlapping teaching period t, require c plus the sum of chosen placements using (g,t) <= 1 and c plus the sum using (i,t) <= 1. No room or consultation-on-consultation exclusion applies. The secondary objective minimizes placement costs minus w_cch times the sum of rewarded windows. The final exported CCH finder scans the full continuous free intervals, so coverage can exceed the MILP's rewarded grid selections. The default weights are 3, 2, 1. The alternative weights are 1, 8, 1.

## Exact room reassignment

Let z_(s,r) be binary for an eligible HSS lecture s placed in room r. Only use rooms large enough for that section's simulated enrolment E_s and free of unchanged demand across every original period of s. Assign exactly one room per section. At each room-period, at most one changed/eligible section is placed, with other sections treated as fixed. Keep all teaching times and instructor/cohort assignments as given. If there are M eligible sections, minimize (M + 1) times the sum of (C_r - E_s) z_(s,r), plus the number of moves. This integer weighting makes unused seats the primary objective and room changes the exact tie-break. The old comparison uses a source-order smallest-fitting-room heuristic with a running occupancy ledger.

## Bottleneck certificates

For each component, drop other components, cohort occupancy and cohort-size consistency. Maximize the sum of selected room capacities while retaining each source section at most once and preserving room/instructor clashes and fixed occupancy. This relaxation can overestimate the full allocation and therefore gives upper bounds. The dictionaries of room, teacher and cohort occupancy are rebuilt separately by validate_improved.py before interpreting any export as feasible.

## Freeze comparisons and relaxations

The flexible greedy control uses the same placement variables' domains as the MILP. It traverses prospective cohorts in order and tries room-capacity thresholds from largest to smallest, clipped by remaining demand. It chooses the available target with fewest options first for each attempt and prefers lower shift and home-room cost for individual choices. It accepts only complete, conflict-free cohorts. All observed solutions are passed through the same exporter and independent validator.

The demand sweep disables the secondary objective. The preference sweep solves at demand 450 with independently configurable primary and secondary seconds, records signed weighted costs with lower bounds, and fixes the attained integer seat count in the second phase. If no secondary incumbent is available the primary schedule is kept.

Relaxations change one parameter at a time. Wide shifts use ±8 subject to the same weekday grid. Extra cohorts copy component domains, raising the activation limit to eight. Alternate lab domains are observed same-course practical rooms. The split experiment replaces each group by lecture and practical groups and equates their total n. The solver maximizes the sum across both types and divides by two in the report. It omits cross-type student conflicts, which is why its output is a relaxation certificate and CCH is skipped. All four scenarios retain the room and instructor exclusions and assumed room capacities.
