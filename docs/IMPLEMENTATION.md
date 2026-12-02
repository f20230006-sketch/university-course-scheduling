# Final implementation summary

The release retains the original branch-and-bound section assignment, CCH scan and greedy room pass. The reviewed solver adds joint integer selection of sections, rooms, coherent weekly shifts and cohort sizes. Its preference phase fixes the attained seat count before optimizing scheduling preferences. The exact room-only pass keeps non-room assignments fixed.

The verified four- and five-course seat maxima are 180 and 120. On identical reviewed inputs greedy reached those seat counts, while the 30-second MILP runs improved same-room lecture pairs. The exact elective room model matched the greedy result on the BITS cases and improved the synthetic swap case. See [the accepted freeze results](evidence/DEVELOPMENT-FREEZE.md) for observations and scope.

Timetable records come from the university. Capacities and room suitability are assumptions. Registrations and demand are simulated. Feasibility claims cover the reviewed modeled activities and known fixed occupancy. Apparent source overlaps still require registrar confirmation for operational use, which is outside the declared experimental scope.
