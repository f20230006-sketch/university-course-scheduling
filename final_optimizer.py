"""Run the fixed-pattern BITS sectioning and room reassignment experiments."""
import csv
import itertools
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "datasets/working/2026-27_sem1"
OUT = ROOT / "final-project/results"
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
CORE = ("BIO F101", "CS F111", "EEE F111", "MATH F113")
COMPONENTS = [(c, "L") for c in CORE] + [(c, "P") for c in CORE[:2]]


def read(name):
    with (SOURCE / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    if rows:
        with (OUT / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)


def minutes(value):
    h, m = map(int, value.split(":"))
    return h * 60 + m


def clock(value):
    return f"{value//60:02}:{value%60:02}"


def cch(busy):
    for day in DAYS:
        end = 720 if day == "Friday" else 940
        start = 450
        for _, a, b in sorted(t for t in busy if t[0] == day):
            if min(a, end) - start >= 60:
                return day, clock(start), clock(start + 60)
            start = max(start, b)
        if end - start >= 60:
            return day, clock(start), clock(start + 60)
    return None


def capacity(room, rooms):
    if room.startswith("1") and room.isdigit() and room not in {"101", "105", "165"}:
        return 30
    return rooms[room]


def core_search(options, goal, limit=1500):
    """Search disjoint bundles. Bound with independent residual component capacities."""
    best, best_score, nodes, cutoff = [], (0, 0, 0), 0, False
    masks = [0] * (len(COMPONENTS) + 1)

    def visit(index, chosen, seats, same_room, available):
        nonlocal best, best_score, nodes, cutoff
        if best_score[0] >= goal:
            return
        if nodes >= limit:
            cutoff = True
            return
        nodes += 1
        score = (min(goal, seats), same_room, available)
        if score > best_score:
            best, best_score = chosen[:], score
        if seats >= goal:
            return
        feasible = []
        residual = [dict() for _ in masks]
        for pos in range(index, len(options)):
            option = options[pos]
            if any(a & b for a, b in zip(masks, option["mask"])):
                continue
            feasible.append((pos, option))
            for i, (bit, cap) in enumerate(zip(option["mask"], option["caps"])):
                residual[i][bit] = max(cap, residual[i].get(bit, 0))
        upper = seats + min(sum(r.values()) for r in residual)
        if upper < best_score[0]:
            return
        # Score diagnostics do not require exhaustive tie-breaking.
        if min(goal, upper) == best_score[0]:
            return
        for pos, option in feasible:
            if best_score[0] >= goal:
                return
            if nodes >= limit:
                cutoff = True
                return
            for i, bit in enumerate(option["mask"]):
                masks[i] |= bit
            visit(pos + 1, chosen + [option], seats + option["seats"],
                  same_room + option["room_pairs"], available + option["cch_count"])
            for i, bit in enumerate(option["mask"]):
                masks[i] ^= bit

    visit(0, [], 0, 0, 0)
    return best, nodes, cutoff


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sections = read("sections")
    rooms = {r["room"]: int(r["capacity_assumed"]) for r in read("room_capacity_assumptions")}
    periods, teacher_busy = defaultdict(set), defaultdict(set)
    for row in read("teacher_weekly_timetable"):
        if row["day"] == "Friday" and int(row["period"]) > 5:
            continue
        slot = (row["day"], minutes(row["start"]), minutes(row["end"]))
        periods[row["record_id"]].add(slot)
        teacher_busy[row["teacher_label_id"]].add(slot)
    room_busy = Counter((s["room"], t) for s in sections for t in periods[s["record_id"]] if s["room"])
    labels = Counter(s["section_id"] for s in sections)
    valid = [s for s in sections if s["room"] in rooms and s["teacher_label_id"] != "UNKNOWN"
             and not s["review_flags"] and labels[s["section_id"]] == 1 and periods[s["record_id"]]]
    # Selected record pairs must also be free of teacher/room collision within this model.
    pools = [[s for s in valid if (s["course_code"], s["component"]) == key] for key in COMPONENTS]
    options = []
    for choices in itertools.product(*(enumerate(pool) for pool in pools)):
        records = [row for _, row in choices]
        times = [periods[row["record_id"]] for row in records]
        busy = set().union(*times)
        if len(busy) != sum(map(len, times)):
            continue
        practical_rooms = [row["room"] for row in records if row["component"] == "P"]
        if not all(practical_rooms):
            continue
        caps = [capacity(row["room"], rooms) for row in records]
        # Resource collisions between different selected cohorts are checked by
        # sharing a bit for a conflicting resource slot, below.
        windows = [cch(busy | teacher_busy[row["teacher_label_id"]]) for row in records]
        lecture = [r["room"] for r in records if r["component"] == "L"]
        options.append(dict(records=records, busy=busy, windows=windows,
                            mask=tuple(1 << i for i, _ in choices), caps=caps, seats=min(caps),
                            room_pairs=sum(a == b for a,b in itertools.combinations(lecture,2)),
                            cch_count=sum(w is not None for w in windows)))
    options.sort(key=lambda o: (-o["seats"], -o["room_pairs"], -o["cch_count"]))
    # Published conflicts outside this subset are reported separately. Within
    # selected cohorts, discard conflicting resource pairs via extra mask bits.
    resources = {}
    for s in valid:
        rid = s["record_id"]
        resources[rid] = {(kind, s[key], slot) for slot in periods[rid]
                          for kind,key in [("room","room"),("teacher","teacher_label_id")]}
    resource_ids = {r:i for i,r in enumerate(sorted(set.union(set(), *resources.values())))}
    for o in options:
        o["resources"] = sum(1 << resource_ids[r] for r in set().union(*(resources[s["record_id"]] for s in o["records"])))
    # A final mask tracks conflicts. Its residual bound is the sum of distinct bundle capacities.
    for o in options:
        o["mask"] += (o["resources"],)
        o["caps"].append(o["seats"])
    started = time.perf_counter()
    upper_bound = min(sum(capacity(s["room"], rooms) for s in pool) for pool in pools)
    chosen, nodes, cutoff = core_search(options, upper_bound)
    elapsed = time.perf_counter() - started
    baseline, occupied = [], 0
    for option in sorted(options, key=lambda o: tuple(r["record_id"] for r in o["records"])):
        if not occupied & option["resources"]:
            baseline.append(option)
            occupied |= option["resources"]
    assignments, consultations, students = [], [], []
    used = 0
    occupied = 0
    for i, option in enumerate(chosen, 1):
        if occupied & option["resources"]:
            raise RuntimeError("Resource clash across cohorts")
        occupied |= option["resources"]
        cohort = f"C{i:02}"
        for j in range(option["seats"]):
            used += 1
            students.append(dict(student_id=f"SIM{used:04}", cohort=cohort, source="synthetic"))
        for row, window, cap in zip(option["records"], option["windows"], option["caps"]):
            if option["seats"] > cap:
                raise RuntimeError("Capacity violation")
            assignments.append({k:row[k] for k in ("section_id","course_code","component","room","teacher_label_id")} |
                               dict(cohort=cohort, simulated_enrolment=option["seats"], capacity=cap))
            if window:
                day, start, end = window
                a, b = minutes(start), minutes(end)
                assert b-a == 60 and not any(d == day and x < b and a < y for d,x,y in option["busy"] | teacher_busy[row["teacher_label_id"]])
                consultations.append(dict(cohort=cohort, section_id=row["section_id"], day=day, start=start, end=end))
    write("cohort_assignments", assignments)
    write("simulated_students", students)
    write("consultation_hours", consultations)
    experiments = [dict(simulated_demand=n, served=min(n,used), unserved=max(0,n-used)) for n in (400,450,500,1000)]
    write("demand_sensitivity", experiments)
    for demand in experiments:
        total = demand["simulated_demand"]
        registered = students[:total] + [
            dict(student_id=f"SIM{i:04}", cohort="", source="synthetic")
            for i in range(len(students) + 1, total + 1)
        ]
        write(f"students_demand_{total}", [
            row | dict(status="assigned" if row["cohort"] else "unserved",
                       requested_courses=";".join(CORE))
            for row in registered
        ])
    # Explicit scenario label: HSS-coded lectures are treated as non-core.
    lecture_rooms = {s["room"] for s in valid if s["component"] == "L"} - {s["room"] for s in sections if s["component"] == "P"}
    def room_pass(extra):
        occupancy = room_busy.copy()
        changes = []
        for s in valid:
            if not s["course_code"].startswith("HSS ") or s["component"] != "L":
                continue
            original, rid = s["room"], s["record_id"]
            cap = capacity(original, rooms)
            count = min(cap, 12 + sum(map(ord, rid)) % 21 + extra)
            slots = periods[rid]
            if any(occupancy[original,t] != 1 for t in slots):
                continue
            candidates = [r for r in lecture_rooms if count <= capacity(r,rooms) < cap
                          and all(occupancy[r,t] == 0 for t in slots)]
            target = min(candidates, key=lambda r:(capacity(r,rooms),r), default=original)
            if target != original:
                for t in slots:
                    occupancy[original,t] -= 1
                    occupancy[target,t] += 1
            assert count <= capacity(target,rooms)
            changes.append(dict(section_id=s["section_id"],course_code=s["course_code"],enrolment=count,
                                original_room=original, assigned_room=target, periods=len(slots),
                                unused_before=cap-count, unused_after=capacity(target,rooms)-count))
        assert all(v <= max(1, room_busy[k]) for k,v in occupancy.items())
        return changes
    sensitivity = []
    for extra in (0,15):
        room_start = time.perf_counter()
        rows = room_pass(extra)
        room_seconds = time.perf_counter() - room_start
        write(f"room_pass_plus_{extra}", rows)
        sensitivity.append(dict(extra_students=extra, evaluated=len(rows), seconds=room_seconds,
                                moved=sum(r["original_room"] != r["assigned_room"] for r in rows),
                                room_periods_released=sum(r["periods"] for r in rows if r["original_room"] != r["assigned_room"]),
                                unused_before=sum(r["unused_before"] for r in rows),
                                unused_after=sum(r["unused_after"] for r in rows)))
    summary = dict(semester="2026-27_sem1", component_pool_sizes=dict(zip((f"{c} {p}" for c,p in COMPONENTS),map(len,pools))),
                   compatible_bundles=len(options), cohorts=len(chosen), served=used, baseline_seats=sum(o["seats"] for o in baseline),
                   cch_count=len(consultations), cch_eligible=len(assignments), lecture_same_room_pairs=sum(o["room_pairs"] for o in chosen),
                   capacity_upper_bound=upper_bound, nodes=nodes, seconds=elapsed, node_limit_reached=cutoff, demand=experiments, room_pass=sensitivity)
    (OUT/"summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
