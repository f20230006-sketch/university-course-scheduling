"""Audit source collision candidates without exporting faculty names."""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "datasets/working/2026-27_sem1"
OUT = ROOT / "docs" / "evidence"
PRIVATE = ROOT / "datasets/bits/2026-27_sem1/dataset.json"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def signature(row):
    return row["room"], tuple(sorted(row["slots"])), row["canonical"]


def prepare():
    raw = {r["record_id"]:r for r in json.loads(PRIVATE.read_text(encoding="utf-8"))["sections"]}
    rows = {r["record_id"]:r for r in read(WORK/"sections.csv")}
    schedule = defaultdict(list)
    for slot in read(WORK/"teacher_weekly_timetable.csv"):
        cap = 5 if slot["day"] == "Friday" else 9
        if 1 <= int(slot["period"]) <= cap:
            schedule[slot["record_id"]].append((slot["day"], int(slot["period"])))
    course_data = json.loads(PRIVATE.read_text(encoding="utf-8"))["courses"]
    titles = {r["course_code"]: " ".join(r["title"].casefold().split()) for r in course_data}
    names = {}
    for rid, r in raw.items():
        label = r["instructor_raw"].strip().casefold()
        names[rid] = tuple(p.strip() for p in re.split(r"[,;&/]|\band\b",label) if p.strip())
    bad = {"tba","lab instructor","to be announced"}
    aliases = {name:f"F{i:04}" for i,name in enumerate(sorted({n for parts in names.values() for n in parts if n not in bad}),1)}
    for rid, r in rows.items():
        r["canonical"] = tuple(sorted({aliases[n] for n in names[rid] if n in aliases}))
        r["single"] = len(names[rid]) == len(r["canonical"]) == 1 and r["teacher_label_id"] != "UNKNOWN"
        r["slots"] = sorted(set(schedule[rid]))
        r["title_key"] = titles.get(r["course_code"],"")
    return rows


def biology_alias(a,b):
    codes = {a["course_code"],b["course_code"]}
    return len(codes)==2 and codes <= {"BIO F101","BIO F110","BIO U101"} and a["component"] == b["component"] and bool(a["room"] and a["slots"] and a["canonical"]) and signature(a)==signature(b)


def classify(a,b):
    same = bool(a["room"] and a["slots"] and a["canonical"]) and signature(a)==signature(b)
    if a["section_id"]==b["section_id"]:
        return "duplicate_exact" if same else "continuation_or_repeated_key"
    if biology_alias(a,b):
        return "biology_parallel_listing"
    if same:
        return "possible_parallel_listing"
    if a["course_code"] != b["course_code"] and a["title_key"] and a["title_key"] == b["title_key"] and a["component"] == b["component"]:
        return "same_title_possible_shared_offering"
    if a["review_flags"] or b["review_flags"] or not a["single"] or not b["single"]:
        return "ambiguous_source"
    return "distinct_record_overlap_review"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows=prepare()
    findings=[]
    counts=defaultdict(Counter)
    for item in read(WORK/"candidate_conflicts.csv"):
        a,b=rows[item["record_a"]],rows[item["record_b"]]
        slot=(item["day"],int(item["period"]))
        category=classify(a,b) if slot in a["slots"] and slot in b["slots"] else "outside_supported_period_grid"
        findings.append(item | {"audit_category":category})
        counts[item["resource_type"]][category]+=1
    with (OUT/"source_collision_audit.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=findings[0])
        w.writeheader()
        w.writerows(findings)
    # Scheduling tables contain only pseudonyms and source row identifiers.
    (OUT/"catalog.json").write_text(json.dumps({k:{f:v for f,v in r.items() if f!="title_key"} for k,r in rows.items()}, indent=2),encoding="utf-8")
    (OUT/"source_collision_summary.json").write_text(json.dumps(counts,indent=2),encoding="utf-8")
    print(json.dumps(counts,indent=2))


if __name__=="__main__":
    main()
