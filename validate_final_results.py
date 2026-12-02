import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

out = Path('final-project/results')
src = Path('datasets/working/2026-27_sem1')
def records(folder, name):
    with (folder / f'{name}.csv').open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

source = records(src, 'sections')
sections = {s['record_id']:s for s in source}
keys = Counter(s['section_id'] for s in source)
unique = {s['section_id']:s for s in source if keys[s['section_id']]==1}
periods = defaultdict(set)
for row in records(src,'teacher_weekly_timetable'):
    if row['day']=='Friday' and int(row['period'])>5: continue
    periods[row['record_id']].add((row['day'],row['start'],row['end']))
occupancy = Counter((s['room'],t) for s in source if s['room'] for t in periods[s['record_id']])
teacher = defaultdict(set)
for s in source: teacher[s['teacher_label_id']].update(periods[s['record_id']])
students = Counter(s['cohort'] for s in records(out,'simulated_students'))
usage = {name:Counter() for name in ('cohort','teacher','room')}
by_cohort = defaultdict(set)
by_section = {}
components = defaultdict(set)
for a in records(out,'cohort_assignments'):
    s=unique[a['section_id']]
    assert a['room']==s['room'] and a['teacher_label_id']==s['teacher_label_id']
    assert students[a['cohort']]==int(a['simulated_enrolment'])<=int(a['capacity'])
    key=(a['course_code'],a['component'])
    assert key not in components[a['cohort']]
    components[a['cohort']].add(key)
    by_section[a['section_id']]=a
    slots=periods[s['record_id']]
    by_cohort[a['cohort']].update(slots)
    for name, key in [('cohort',a['cohort']),('teacher',a['teacher_label_id']),('room',a['room'])]:
        usage[name].update((key,t) for t in slots)
assert all(len(v)==6 for v in components.values())
clashes={k:sum(n-1 for n in v.values() if n>1) for k,v in usage.items()}
assert not any(clashes.values())
def minute(value):
    h,m=map(int,value.split(':'))
    return 60*h+m
windows=records(out,'consultation_hours')
for w in windows:
    a=by_section[w['section_id']]
    assert w['cohort']==a['cohort']
    assert minute(w['end'])-minute(w['start'])==60
    assert all(day!=w['day'] or start>=w['end'] or end<=w['start']
               for day,start,end in by_cohort[w['cohort']] | teacher[a['teacher_label_id']])
for extra in (0,15):
    moves=records(out,f'room_pass_plus_{extra}')
    actual=occupancy.copy()
    for m in moves:
        s=unique[m['section_id']]
        assert s['course_code'].startswith('HSS ') and s['component']=='L'
        assert s['room']==m['original_room'] and int(m['unused_after'])>=0
        if m['original_room']==m['assigned_room']: continue
        for t in periods[s['record_id']]:
            actual[m['original_room'],t]-=1
            actual[m['assigned_room'],t]+=1
    assert all(0<=n<=max(1,occupancy[k]) for k,n in actual.items())
source_clashes=Counter(r['resource_type'] for r in records(src,'candidate_conflicts'))
report=dict(modeled_conflicts=clashes, checked_cch=len(windows),
            new_room_conflicts=0, source_candidate_pairs=dict(source_clashes))
(out/'validation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
