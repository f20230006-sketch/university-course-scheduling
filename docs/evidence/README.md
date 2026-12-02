# Verified experiment evidence

| Evidence | Files |
|---|---|
| Accepted results and reproducibility | [Development freeze](DEVELOPMENT-FREEZE.md) |
| Mathematical model | [Formulation](FORMULATION.md) |
| Source review | [Implementation audit](IMPLEMENTATION-AUDIT.md), [candidate clashes](source_collision_audit.csv), [classification summary](source_collision_summary.json) |
| Fair comparison | [Greedy vs MILP](freeze_fair_comparison.csv), [historical comparison](method_comparison.csv) |
| Demand and bottlenecks | [Sensitivity scenarios](freeze_sensitivity.csv), [four-course bounds](demand_450_component_bounds.csv), [five-course bounds](expanded_component_bounds.csv), [graph](freeze_demand.png) |
| Preference budgets | [Results](freeze_budgets.csv), [graph](freeze_preference_budgets.png) |
| Elective rooms | [BITS comparison](freeze_room_comparison.csv), [synthetic swap](freeze_synthetic_room.csv), [seat-fit graph](room_fit.png) |
| Sample weekly timetable | [Four-course placements](freeze_four_30s_placements.csv), [consultations](freeze_four_30s_cch.csv), [instance manifest](freeze_four_30s_instance.json) |
| Independent verification | [Validation results](independent_validation.json) |

Per-case placement and CCH files use matching filename prefixes. The instance manifests identify fixed records and any hypothetical relaxation used for verification. The catalog is a required pseudonymous input. See [the demo guide](../DEMO.md) for the fresh-checkout command sequence.
