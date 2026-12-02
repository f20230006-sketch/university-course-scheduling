"""Reproduce the freeze experiments without touching the report or slides."""
import argparse
import json
from improved_optimizer import exam, write, capacity, read, ROOT, WORK, OUT

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--primary",type=float,default=12)
    p.add_argument("--budgets",type=float,nargs="+",default=[5,30,60])
    p.add_argument("--set",choices=["budgets","sensitivity"],required=True)
    args=p.parse_args()
    catalog=json.loads((OUT/"catalog.json").read_text(encoding="utf-8"))
    catalog={k:r|{"slots":[tuple(t) for t in r["slots"]]} for k,r in catalog.items()}
    rooms={r["room"]:int(r["capacity_assumed"]) for r in read(WORK/"room_capacity_assumptions.csv")}
    rooms={r:capacity(r,rooms) for r in rooms}
    def run(label,n=450,**kwargs):
        result=exam(catalog,rooms,n,label,primary_seconds=args.primary,**kwargs)
        print(label,result["served"],result["seat_status"],result["preference_status"],flush=True)
        return result
    if args.set=="budgets":
        table=[]
        for expanded in (False,True):
            scope="five" if expanded else "four"
            for budget in args.budgets:
                table.append(run(f"freeze_{scope}_{budget:g}s",expanded=expanded,preference_seconds=budget))
                write("freeze_budgets",table)
    else:
        table=[]
        for scope in ("four","five"):
            expanded=scope=="five"
            table.append(run(f"freeze_{scope}_greedy",expanded=expanded,greedy=True,preference_seconds=0))
            for n in (60,120,180,240,400,500,1000):
                table.append(run(f"freeze_{scope}_demand_{n}",n,expanded=expanded,preference_seconds=0))
                table.append(run(f"freeze_{scope}_greedy_demand_{n}",n,expanded=expanded,greedy=True,preference_seconds=0))
            for tag,changes in [
                ("wide_shift",{"shift_limit":8}),
                ("extra_cohorts",{"cohort_limit":8}),
                ("alternate_labs",{"alternate_labs":True}),
                ("split_bundle",{"split_bundle":True})]:
                table.append(run(f"freeze_{scope}_{tag}",expanded=expanded,preference_seconds=0,**changes))
            write("freeze_sensitivity",table)

if __name__=="__main__":
    main()
