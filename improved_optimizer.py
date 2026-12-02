"""Integer scheduling and exact room reassignment for the reviewed BITS case."""
import csv
import json
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from time import perf_counter

from audit_timetable import ROOT, WORK, OUT, read, biology_alias
from final_optimizer import DAYS, capacity, cch

if (ROOT/".solver-deps").is_dir():
    sys.path.insert(0, str(ROOT/".solver-deps"))
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix


def write(name, rows):
    if rows:
        with (OUT/f"{name}.csv").open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)


class Model:
    def __init__(self):
        self.cost=[]
        self.maxima=[]
        self.rows=[]
        self.low=[]
        self.high=[]

    def var(self, maximum=1, cost=0):
        self.maxima.append(maximum)
        self.cost.append(cost)
        return len(self.cost)-1

    def constrain(self, coefficients, lower=-float("inf"), upper=float("inf")):
        self.rows.append(coefficients)
        self.low.append(lower)
        self.high.append(upper)

    def solve(self, seconds):
        ii,jj,aa=[],[],[]
        for i,row in enumerate(self.rows):
            for j,value in row.items():
                ii.append(i); jj.append(j); aa.append(value)
        matrix=coo_matrix((aa,(ii,jj)),shape=(len(self.rows),len(self.cost))).tocsc()
        return milp(self.cost,integrality=[1]*len(self.cost),bounds=Bounds(0,self.maxima),
                    constraints=LinearConstraint(matrix,self.low,self.high),
                    options={"time_limit":seconds,"mip_rel_gap":0.0})


def interval(slot):
    day,p=slot
    start=450+55*(p-1)
    return day,start,start+50


def overlaps(slot, day, start):
    d,a,b=interval(slot)
    return d==day and a<start+60 and start<b


def shifted(slots, delta):
    result=tuple((d,p+delta) for d,p in slots)
    return result if all(1<=p<=(5 if d=="Friday" else 9) for d,p in result) else ()


def checked(condition, description):
    if not condition:
        raise ValueError(description)


def report(result):
    label={0:"optimal",1:"limit",2:"infeasible",3:"unbounded",4:"solver_error"}
    return label.get(result.status,str(result.status))


def greedy_incumbent(options, targets, groups, rooms, demand, seats, active, size, home, weights):
    """Commit complete cohorts in order, trying seat thresholds from largest to smallest."""
    from types import SimpleNamespace
    placement = defaultdict(list)
    for o in options:
        j,g,section,teacher,room,delta,slots,var=o
        keys={("section",section["record_id"])}
        for t in slots:
            keys.update({("teacher",teacher,t),("room",room,t),("cohort",g,t)})
        placement[j].append((o,keys))
    for candidates in placement.values():
        candidates.sort(key=lambda pair: (
            weights[0]*abs(pair[0][5])+weights[1]*int(pair[0][2]["component"]=="L" and pair[0][4]!=home[pair[0][1]]),
            rooms[pair[0][4]],pair[0][2]["record_id"],pair[0][4]))
    x=[0]*size
    used=set()
    remaining=demand
    for g in groups:
        required=[j for j,(group,_,_) in enumerate(targets) if group==g]
        for limit in sorted({min(remaining,c) for c in rooms.values()}-{0},reverse=True):
            available={j:[(o,k) for o,k in placement[j] if rooms[o[4]]>=limit and not used & k] for j in required}
            trial=set()
            chosen=[]
            for j in sorted(required,key=lambda j:(len(available[j]),j)):
                found=next(((o,k) for o,k in available[j] if not trial & k),None)
                if found is None:
                    break
                o,k=found
                trial.update(k)
                chosen.append(o)
            if len(chosen)!=len(required):
                continue
            used.update(trial)
            for o in chosen: x[o[-1]]=1
            x[seats[g]]=limit
            x[active[g]]=1
            remaining-=limit
            break
    return SimpleNamespace(x=x,fun=remaining-demand,status=-1,mip_gap=None)


DEFAULT_PREFERENCE_SECONDS = 30


def exam(catalog, rooms, demand, label, weights=(3,2,1), closure="", expanded=False, fixed=False, diagnose=False, primary_seconds=8, preference_seconds=DEFAULT_PREFERENCE_SECONDS, greedy=False, shift_limit=3, cohort_limit=6, alternate_labs=False, split_bundle=False):
    started=perf_counter()
    seed=read(ROOT/"final-project/results/cohort_assignments.csv")
    by_key=defaultdict(list)
    for r in catalog.values(): by_key[r["section_id"]].append(r)
    usable=lambda r: r["single"] and not r["review_flags"] and r["room"] in rooms and bool(r["slots"]) and len(by_key[r["section_id"]])==1
    groups=sorted({r["cohort"] for r in seed})
    targets=[]
    for row in seed:
        original=by_key[row["section_id"]][0]
        pool=[r for r in catalog.values() if (r["course_code"],r["component"]) == (original["course_code"],original["component"])]
        targets.append((row["cohort"],original,[r for r in pool if usable(r)]))
    if expanded:
        for g in groups:
            for component in ("L","P"):
                pool=[r for r in catalog.values() if usable(r) and r["course_code"]=="BITS F110" and r["component"]==component]
                targets.append((g,None,pool))
    if cohort_limit>len(groups):
        template=[(original,pool) for g,original,pool in targets if g==groups[0]]
        for index in range(len(groups)+1,cohort_limit+1):
            targets.extend((f"C{index:02}",original,pool) for original,pool in template)
    if split_bundle:
        targets=[(g+("P" if (original or pool[0])["component"]=="P" else "L"),original,pool)
                 for g,original,pool in targets if original or pool]
        groups=sorted({g for g,_,_ in targets})
    else:
        groups=sorted({g for g,_,_ in targets})
    # Alternative pools are the study's controlled offerings. Unselected alternatives are not timetabled.
    controlled={r["record_id"] for _,original,pool in targets for r in pool+([original] if original else [])}
    removed={r["record_id"] for r in catalog.values() if any(biology_alias(r,catalog[id]) for id in controlled if catalog[id]["course_code"]=="BIO F101")}
    fixed_rows=[r for r in catalog.values() if r["record_id"] not in controlled|removed]
    occupied={(r["room"],t) for r in fixed_rows for t in r["slots"] if r["room"]}
    staff={(i,t) for r in fixed_rows for i in r["canonical"] for t in r["slots"]}
    practical_rooms={r["room"] for r in catalog.values() if r["component"]=="P"}
    lecture_rooms={r["room"] for r in catalog.values() if usable(r) and r["component"]=="L"}-practical_rooms
    home={g:Counter(r["room"] for r in seed if r["cohort"]==(g[:-1] if split_bundle else g) and r["component"]=="L").most_common(1)[0][0] if any(r["cohort"]==(g[:-1] if split_bundle else g) for r in seed) else "" for g in groups}
    m=Model()
    seats={g:m.var(demand,-1) for g in groups}
    active={g:m.var() for g in groups}
    for g in groups: m.constrain({active[g]:1,seats[g]:-1},upper=0)
    m.constrain(dict.fromkeys(seats.values(),1),upper=demand*(2 if split_bundle else 1))
    m.constrain(dict.fromkeys(active.values(),1),upper=cohort_limit*(2 if split_bundle else 1))
    if split_bundle:
        lecture={v:1 for g,v in seats.items() if g.endswith("L")}
        practical={v:-1 for g,v in seats.items() if g.endswith("P")}
        m.constrain(lecture|practical,0,0)
    resource=defaultdict(list)
    options=[]
    per_target=defaultdict(list)
    lab_by_course=defaultdict(set)
    for s in catalog.values():
        if s["component"]=="P" and s["room"] in rooms and s["slots"] and not s["review_flags"]:
            lab_by_course[s["course_code"]].add(s["room"])
    for j,(g,original,pool) in enumerate(targets):
        caps={seats[g]:1}
        for s in pool:
            teacher=s["canonical"][0]
            candidates=({s["room"]} if fixed or s["component"]=="P" else lecture_rooms|{s["room"]})-{closure}
            if alternate_labs and not fixed and s["component"]=="P":
                candidates |= lab_by_course[s["course_code"]]-{closure}
            for delta in ((0,) if fixed else range(-shift_limit,shift_limit+1)):
                slots=shifted(s["slots"],delta)
                if not slots or any((teacher,t) in staff for t in slots):
                    continue
                for room in sorted(candidates):
                    if any((room,t) in occupied for t in slots): continue
                    var=m.var()
                    option=(j,g,s,teacher,room,delta,slots,var)
                    options.append(option)
                    per_target[j].append(option)
                    caps[var]=-rooms[room]
                    resource["section",s["record_id"]].append(var)
                    for t in slots:
                        for key in (("teacher",teacher,t),("room",room,t),("cohort",g,t)):
                            resource[key].append(var)
        m.constrain({o[-1]:1 for o in per_target[j]}|{active[g]:-1},0,0)
        m.constrain(caps,upper=0)
    for indices in resource.values():
        if len(indices)>1: m.constrain(dict.fromkeys(indices,1),upper=1)
    diagnostics=defaultdict(set)
    for j,g,section,teacher,room,delta,slots,var in options:
        diagnostics[(section["course_code"],section["component"])].add(section["record_id"])
    metadata=dict(shift_limit=shift_limit, alternate_labs=alternate_labs, split_bundle=split_bundle, cohort_limit=cohort_limit, fixed_records=[r["record_id"] for r in fixed_rows], closure=closure,
                  components=sorted({(r["course_code"],r["component"]) for _,original,pool in targets for r in pool+([original] if original else [])}),
                  eligible_sections={f"{c} {t}":len(ids) for (c,t),ids in sorted(diagnostics.items())})
    if not diagnose:
        (OUT/f"{label}_instance.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
    if fixed:
        already_used=set()
        first_fit=0
        for g in groups:
            indices=[j for j,(group,_,_) in enumerate(targets) if group==g]
            for bundle in product(*(per_target[j] for j in indices)):
                tokens=[key for _,_,sec,i,r,_,slots,_ in bundle for t in slots
                        for key in (("teacher",i,t),("room",r,t),("cohort",g,t))]
                if len(set(tokens))==len(tokens) and not already_used.intersection(tokens):
                    already_used.update(tokens)
                    first_fit += min(rooms[o[4]] for o in bundle)
                    break
        metadata["reviewed_first_fit_seats"]=min(first_fit,demand)
        (OUT/f"{label}_instance.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
    if diagnose:
        bounds=[]
        for course,component in sorted(diagnostics):
            sub=Model()
            local={}
            for _,_,s,i,r,_,slots,v in options:
                if (s["course_code"],s["component"])==(course,component):
                    local[v]=sub.var(cost=-rooms[r])
            for key,ids in resource.items():
                if key[0]=="cohort":
                    continue
                indices=[local[v] for v in ids if v in local]
                if len(indices)>1: sub.constrain(dict.fromkeys(indices,1),upper=1)
            capacity_result=sub.solve(3)
            upper=getattr(capacity_result,"mip_dual_bound",None)
            bounds.append(dict(case=label,course=course,component=component,
                               status=report(capacity_result),seat_upper_bound=round(-upper) if upper is not None else ""))
        write(label+"_component_bounds",bounds)
        return {}
    if greedy:
        primary=greedy_incumbent(options,targets,groups,rooms,demand,seats,active,len(m.cost),home,weights)
    else:
        primary=m.solve(primary_seconds)
    primary_elapsed=perf_counter()-started
    result=dict(case=label,demand=demand,seat_status="heuristic" if greedy else report(primary),served="",unserved="",seat_gap="",
                seat_upper="",active_cohorts="",eligible_sections="",preference_status="not_run",preference_gap="",preference_objective="",preference_bound="",preference_runtime="",budget=preference_seconds,primary_runtime=round(primary_elapsed,3),cch="",home_matches="",
                lecture_room_pairs="",hard_conflicts="",seat_utilization="",unused_seats="",
                variables=len(m.cost),seconds=0,closure=closure)
    if primary.x is None:
        result["seconds"]=round(perf_counter()-started,3)
        return result
    attained=round(-primary.fun)//(2 if split_bundle else 1)
    seat_bound=getattr(primary,"mip_dual_bound",None)
    result.update(served=attained,unserved=demand-attained,seat_gap=primary.mip_gap,seat_upper=round(-seat_bound/(2 if split_bundle else 1),5) if seat_bound is not None else "")
    m.constrain(dict.fromkeys(seats.values(),1),attained*(2 if split_bundle else 1),attained*(2 if split_bundle else 1))
    m.cost=[0]*len(m.cost)
    for j,g,s,teacher,room,delta,slots,var in options:
        m.cost[var]=weights[0]*abs(delta)+weights[1]*int(s["component"]=="L" and room!=home[g])
    # Use representative grid starts to bound MILP size. Export validation uses the full interval scan.
    windows=defaultdict(list)
    if weights[2] and preference_seconds and not greedy and not split_bundle:
        starts=[(d,a) for d in DAYS for a in (450,555,665,775,885)
                if a+60<=(720 if d=="Friday" else 940)]
        # Group x by cohort / instructor / pattern to avoid repeating room alternatives.
        for j,(g,_,_) in enumerate(targets):
            for teacher in sorted({o[3] for o in per_target[j]}):
                membership={o[-1]:-1 for o in per_target[j] if o[3]==teacher}
                for day,a in starts:
                    if any(i==teacher and overlaps(t,day,a) for i,t in staff):
                        continue
                    w=m.var(cost=-weights[2])
                    windows[j].append(w)
                    m.constrain(membership|{w:1},upper=0)
                    for t in ((day,p) for p in range(1,10)):
                        if not overlaps(t,day,a): continue
                        for key in (("cohort",g,t),("teacher",teacher,t)):
                            blockers=resource.get(key)
                            if blockers: m.constrain(dict.fromkeys(blockers,1)|{w:1},upper=1)
            if windows[j]: m.constrain(dict.fromkeys(windows[j],1),upper=1)
    x=primary.x
    if preference_seconds and not greedy:
        preference_start=perf_counter()
        secondary=m.solve(preference_seconds)
        if secondary.x is not None:
            x=secondary.x
        result.update(preference_status=report(secondary),preference_gap=getattr(secondary,"mip_gap",None),
                      preference_objective=secondary.fun,preference_bound=getattr(secondary,"mip_dual_bound",None),
                      preference_runtime=round(perf_counter()-preference_start,3))
    result.update(variables=len(m.cost),seconds=round(perf_counter()-started,3))
    picked=[o for o in options if x[o[-1]]>.5]
    expected={j for j,(g,_,_) in enumerate(targets) if x[active[g]]>.5}
    checked(len(picked)==len(expected) and {o[0] for o in picked}==expected,"Exactly one placement per active target")
    slots_by_cohort=defaultdict(set)
    slots_by_teacher=defaultdict(set)
    seen_rooms=set(occupied)
    seen_teachers=set(staff)
    seen_sections=set()
    people={g:round(x[v]) for g,v in seats.items()}
    exported=[]
    for j,g,s,i,r,delta,slots,var in picked:
        checked(s["record_id"] not in seen_sections and people[g]<=rooms[r],"Unique section and fitting room")
        seen_sections.add(s["record_id"])
        checked(s["single"] and i==s["canonical"][0] and slots==shifted(s["slots"],delta),"Instructor and weekly pattern preserved")
        checked(r!=closure and (s["component"]!="P" or r==s["room"] or alternate_labs and r in lab_by_course[s["course_code"]]),"Room closure or lab violation")
        for t in slots:
            checked((r,t) not in seen_rooms and (i,t) not in seen_teachers and t not in slots_by_cohort[g],"Hard time clash")
            seen_rooms.add((r,t)); seen_teachers.add((i,t))
            slots_by_cohort[g].add(t); slots_by_teacher[i].add(t)
        exported.append(dict(cohort=g,section=s["section_id"],record_id=s["record_id"],course=s["course_code"],component=s["component"],
                             instructor=i,room=r,original_room=s["room"],shift=delta,seats=people[g],capacity=rooms[r],periods=json.dumps(slots)))
    cchs=[]
    for j,g,s,i,r,delta,slots,var in picked:
        if not people[g] or split_bundle: continue
        busy={interval(t) for t in slots_by_cohort[g]|slots_by_teacher[i]|{t for staff_id,t in staff if staff_id==i}}
        window=cch(busy)
        if window:
            day,a,b=window
            from final_optimizer import minutes
            aa,bb=minutes(a),minutes(b)
            checked(bb-aa==60 and all(d!=day or y<=aa or bb<=x for d,x,y in busy),"Invalid CCH")
            cchs.append(dict(cohort=g,section=s["section_id"],day=day,start=a,end=b))
    lecture=defaultdict(Counter)
    for row in exported:
        if row["component"]=="L": lecture[row["cohort"]][row["room"]]+=1
    filled=sum(r["seats"] for r in exported)
    total=sum(r["capacity"] for r in exported)
    checked(sum(people.values())==attained*(2 if split_bundle else 1) and attained<=demand,"Export demand mismatch")
    result.update(active_cohorts=sum(n>0 for n in people.values()), eligible_sections=len(exported), cch=len(cchs),home_matches=sum(r["component"]=="L" and r["room"]==home[r["cohort"]] for r in exported),
                  lecture_room_pairs=sum(k*(k-1)//2 for c in lecture.values() for k in c.values()),
                  hard_conflicts=0,seat_utilization=round(filled/total,4) if total else 0,unused_seats=total-filled)
    write(label+"_placements",exported)
    write(label+"_cch",cchs)
    return result


def room_pass(catalog, rooms, extra, seconds=10):
    started=perf_counter()
    old=read(ROOT/f"final-project/results/room_pass_plus_{extra}.csv")
    by_section={r["section_id"]:r for r in catalog.values()}
    chosen={r["section_id"] for r in old}
    busy={(r["room"],t) for r in catalog.values() if r["section_id"] not in chosen for t in r["slots"]}
    counts=Counter(r["section_id"] for r in catalog.values())
    valid_lecture={r["room"] for r in catalog.values() if r["component"]=="L" and r["teacher_label_id"]!="UNKNOWN" and not r["review_flags"] and r["room"] in rooms and counts[r["section_id"]]==1 and r["slots"]}
    valid_lecture-= {r["room"] for r in catalog.values() if r["component"]=="P"}
    m=Model()
    decisions=[]
    resources=defaultdict(list)
    for row in old:
        s=by_section[row["section_id"]]
        count=int(row["enrolment"])
        pool=[]
        for room in sorted(valid_lecture|{s["room"]}):
            if rooms[room]<count or any((room,t) in busy for t in s["slots"]): continue
            var=m.var(cost=(len(old)+1)*(rooms[room]-count)+int(room!=s["room"]))
            pool.append(var)
            decisions.append((row,s,room,var))
            for t in s["slots"]: resources[room,t].append(var)
        m.constrain(dict.fromkeys(pool,1),1,1)
    for indices in resources.values():
        if len(indices)>1: m.constrain(dict.fromkeys(indices,1),upper=1)
    start=perf_counter()
    solved=m.solve(seconds)
    selected=[]
    if solved.x is not None:
        for row,s,room,v in decisions:
            if solved.x[v]<.5: continue
            checked(rooms[room]>=int(row["enrolment"]),"Room capacity")
            for t in s["slots"]:
                checked((room,t) not in busy,"Room pass collision")
                busy.add((room,t))
            selected.append(row|{"assigned_room":room,"unused_after":rooms[room]-int(row["enrolment"])})
        checked(len(selected)==len(old) and len({r["section_id"] for r in selected})==len(old),"Incomplete room pass")
        write(f"room_exact_plus_{extra}",selected)
    return dict(extra_students=extra,sections=len(old),status=report(solved),original=sum(int(r["unused_before"]) for r in old),
                greedy=sum(int(r["unused_after"]) for r in old),exact=sum(r["unused_after"] for r in selected) if selected else "",
                moved=sum(r["assigned_room"]!=r["original_room"] for r in selected),
                gap=getattr(solved,"mip_gap",None),seconds=round(perf_counter()-start,6),total_seconds=round(perf_counter()-started,6))


def main():
    catalog=json.loads((OUT/"catalog.json").read_text(encoding="utf-8"))
    catalog={k:r|{"slots":[tuple(t) for t in r["slots"]]} for k,r in catalog.items()}
    rooms={r["room"]:int(r["capacity_assumed"]) for r in read(WORK/"room_capacity_assumptions.csv")}
    rooms={r:capacity(r,rooms) for r in rooms}
    if "--diagnose" in sys.argv:
        exam(catalog,rooms,450,"demand_450",diagnose=True)
        exam(catalog,rooms,450,"expanded",expanded=True,diagnose=True)
        return
    results=[]
    for demand in [400,450,500,1000]:
        results.append(exam(catalog,rooms,demand,f"demand_{demand}"))
    results.extend([exam(catalog,rooms,450,"closure_101",closure="101"),
                    exam(catalog,rooms,450,"weights_home",weights=(1,8,1)),
                    exam(catalog,rooms,450,"expanded",expanded=True),
                    exam(catalog,rooms,450,"fixed_clean",fixed=True)])
    write("timetable_experiments",results)
    write("room_comparison",[room_pass(catalog,rooms,e) for e in (0,15)])
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
