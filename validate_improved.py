"""Independently verify published MILP CSVs against audited inputs."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "evidence"
WORK = ROOT / "datasets/working/2026-27_sem1"


def load(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def minute(value):
    h,m=map(int,value.split(":"))
    return h*60+m


def validate():
    catalog=json.loads((OUT/"catalog.json").read_text(encoding="utf-8"))
    rooms={r["room"]:int(r["capacity_assumed"]) for r in load(WORK/"room_capacity_assumptions.csv")}
    lecture={r["room"] for r in catalog.values() if r["single"] and not r["review_flags"] and r["component"]=="L" and r["slots"] and r["room"] in rooms}
    lecture-={r["room"] for r in catalog.values() if r["component"]=="P"}
    summary=[]
    experiment_files=[OUT/"timetable_experiments.csv",OUT/"freeze_budgets.csv",OUT/"freeze_sensitivity.csv"]
    lab_rooms=defaultdict(set)
    for s in catalog.values():
        if s["component"]=="P" and s["slots"] and not s["review_flags"] and s["room"] in rooms:
            lab_rooms[s["course_code"]].add(s["room"])
    for stats in (row for path in experiment_files if path.exists() for row in load(path)):
        case=stats["case"]
        if stats["served"]=="":
            continue
        manifest=json.loads((OUT/f"{case}_instance.json").read_text())
        fixed=[catalog[k] for k in manifest["fixed_records"]]
        occupied={(s["room"],d,p) for s in fixed for d,p in s["slots"]}
        teacher=defaultdict(set)
        cohort=defaultdict(set)
        for s in fixed:
            for i in s["canonical"]: teacher[i].update(tuple(t) for t in s["slots"])
        chosen=load(OUT/f"{case}_placements.csv") if int(stats["served"]) else []
        people={}
        sections={}
        components=defaultdict(list)
        for a in chosen:
            s=catalog[a["record_id"]]
            g,i,r=a["cohort"],a["instructor"],a["room"]
            n=int(a["seats"])
            shift=int(a["shift"])
            expected=sorted((d,p+shift) for d,p in s["slots"])
            actual=sorted(tuple(t) for t in json.loads(a["periods"]))
            require(a["record_id"] not in manifest["fixed_records"],f"{case}: fixed record selected")
            require(s["single"] and not s["review_flags"] and s["canonical"]==[i] and s["section_id"]==a["section"],f"{case}: faculty/source identity")
            require(a["section"] not in sections and actual==expected and abs(shift)<=manifest.get("shift_limit",3),f"{case}: section or weekly pattern")
            require(r!=manifest["closure"] and n>0 and rooms[r]>=n and rooms[r]==int(a["capacity"]),f"{case}: capacity or closure")
            require(r==s["room"] or (s["component"]=="L" and r in lecture) or (s["component"]=="P" and manifest.get("alternate_labs") and r in lab_rooms[s["course_code"]]),f"{case}: room type")
            if case=="fixed_clean": require(shift==0 and r==s["room"],"Fixed control altered")
            require(people.setdefault(g,n)==n,f"{case}: inconsistent group sizes")
            sections[a["section"]]=a
            components[g].append((s["course_code"],s["component"]))
            for day,p in actual:
                t=(day,p)
                require(1<=p<=(5 if day=="Friday" else 9),f"{case}: invalid time")
                require((r,day,p) not in occupied and t not in teacher[i] and t not in cohort[g],f"{case}: conflict")
                occupied.add((r,day,p)); teacher[i].add(t); cohort[g].add(t)
        split=manifest.get("split_bundle",False)
        require(sum(people.values())==int(stats["served"])*(2 if split else 1),f"{case}: seat count")
        if split:
            for kind in ("L","P"):
                require(sum(n for g,n in people.items() if g.endswith(kind))==int(stats["served"]),f"{case}: split count")
        for g,actual in components.items():
            required=sorted(tuple(q) for q in manifest["components"] if not split or q[1]==g[-1])
            require(sorted(actual)==required,f"{case}: course component coverage")
        require(len(people)<=manifest.get("cohort_limit",6)*(2 if split else 1),f"{case}: too many cohorts")
        cchs=load(OUT/f"{case}_cch.csv") if int(stats["cch"]) else []
        require(len(cchs)==int(stats["cch"]) and len({c["section"] for c in cchs})==len(cchs),f"{case}: CCH count")
        for c in cchs:
            a=sections[c["section"]]
            left,right=minute(c["start"]),minute(c["end"])
            require(a["cohort"]==c["cohort"] and right-left==60 and 450<=left and right<=(720 if c["day"]=="Friday" else 940),f"{case}: CCH duration")
            for day,p in teacher[a["instructor"]]|cohort[a["cohort"]]:
                start=450+55*(p-1)
                require(day!=c["day"] or start>=right or start+50<=left,f"{case}: CCH overlap")
        summary.append(dict(case=case,placements=len(chosen),consultations=len(cchs),violations=0,scope="relaxation_constraints_only" if split or any([manifest.get("alternate_labs"),manifest.get("shift_limit",3)>3,manifest.get("cohort_limit",6)>6]) else "reviewed_constraints"))
    for n in (0,15):
        legacy=load(ROOT/f"final-project/results/room_pass_plus_{n}.csv")
        rows=load(OUT/f"room_exact_plus_{n}.csv")
        keys={r["section_id"] for r in legacy}
        require(len(rows)==len(keys) and {r["section_id"] for r in rows}==keys,"Non-core target coverage")
        by_id={r["section_id"]:r for r in catalog.values() if r["section_id"] in keys}
        occupancy={(r["room"],tuple(t)) for r in catalog.values() if r["section_id"] not in keys for t in r["slots"]}
        counts={r["section_id"]:int(r["enrolment"]) for r in legacy}
        for row in rows:
            s=by_id[row["section_id"]]
            r=row["assigned_room"]
            require(s["course_code"].startswith("HSS ") and s["component"]=="L" and row["original_room"]==s["room"],"Room-only scope")
            require(rooms[r]>=counts[row["section_id"]],"Room-pass capacity")
            for t in s["slots"]:
                key=r,tuple(t)
                require(key not in occupancy,"Room-pass collision")
                occupancy.add(key)
        summary.append(dict(case=f"room_exact_plus_{n}",placements=len(rows),consultations=0,violations=0))
    (OUT/"independent_validation.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print(f"Validated {len(summary)} exported scenario solutions")


if __name__=="__main__":
    validate()
