"""Room reallocation measurements and a synthetic sequential-greedy counterexample."""
import json
from time import perf_counter
from improved_optimizer import Model, ROOT, WORK, OUT, read, capacity, room_pass, report, write

def synthetic():
    # Both sections share one period. Only B can move to Small.
    rooms={"Large":60,"Medium":30,"Small":20}
    sections=[("A",25,"Large",{"Large","Medium"}),("B",15,"Medium",{"Large","Medium","Small"})]
    occupied={old for _,_,old,_ in sections}
    start=perf_counter()
    greedy={}
    for name,n,old,allowed in sections:
        new=min((r for r in allowed if rooms[r]>=n and (r not in occupied or r==old)),key=rooms.get)
        greedy[name]=new
        occupied.remove(old)
        occupied.add(new)
    greedy_seconds=perf_counter()-start
    m=Model()
    decisions={}
    for name,n,old,allowed in sections:
        for r in sorted(allowed):
            if rooms[r]>=n: decisions[name,r]=m.var(cost=3*(rooms[r]-n)+int(r!=old))
        m.constrain({v:1 for (key,r),v in decisions.items() if key==name},1,1)
    for r in rooms:
        m.constrain({v:1 for (key,room),v in decisions.items() if room==r},upper=1)
    start=perf_counter()
    exact=m.solve(5)
    elapsed=perf_counter()-start
    assert exact.status==0
    chosen={name:r for (name,r),v in decisions.items() if exact.x[v]>.5}
    def metrics(method,assignment,seconds):
        assert len(assignment)==len(sections) and len(set(assignment.values()))==len(sections)
        assert all(assignment[k] in allowed and rooms[assignment[k]]>=n for k,n,_,allowed in sections)
        return dict(method=method,unused=sum(rooms[assignment[k]]-n for k,n,_,_ in sections),
                    moved=sum(assignment[k]!=old for k,_,old,_ in sections),
                    seconds=seconds,assignment=json.dumps(assignment))
    return [metrics("greedy",greedy,greedy_seconds),metrics("exact",chosen,elapsed)]

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--seconds",type=float,default=10)
    args=parser.parse_args()
    audited=json.loads((OUT/"catalog.json").read_text())
    audited={k:r|{"slots":[tuple(t) for t in r["slots"]]} for k,r in audited.items()}
    rooms={r["room"]:int(r["capacity_assumed"]) for r in read(WORK/"room_capacity_assumptions.csv")}
    rooms={r:capacity(r,rooms) for r in rooms}
    legacy=json.loads((ROOT/"final-project/results/summary.json").read_text())
    output=[]
    for row in legacy["room_pass"]:
        exact=room_pass(audited,rooms,row["extra_students"],seconds=args.seconds)
        output.append(exact|{"greedy_moves":row["moved"],"greedy_seconds":row["seconds"],
                              "exact_moves":exact["moved"],"exact_seconds":exact["total_seconds"]})
    write("freeze_room_comparison",output)
    write("freeze_synthetic_room",synthetic())

if __name__=="__main__":
    main()
