"""Create name-free working tables from source-preserving timetable extraction."""
import csv
import itertools
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent


def write(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def capacity(room):
    room = re.sub(r'\s+', '', room).upper()
    value, upper, reason = 60, 60, 'MOM general default; room-specific verification required'
    if re.fullmatch(r'1\d\d', room):
        value = upper = 60 if room in {'101','105','165'} else 30
        reason = '17 Nov MOM: named large classroom' if value == 60 else 'Latest clarification: unidentified first-floor default 30; large rooms not yet identified'
    if re.fullmatch(r'3\d\d', room):
        value, upper, reason = 60, 70, '17 Nov MOM: third-floor capacity assumption; room type determined separately'
    if room in {'219A','219B','334','332'}:
        value = {'219A':10, '219B':20, '334':100, '332':50}[room]
        upper, reason = value, 'MOM room-specific assumption'
    elif room in {'333','335','336'}:
        value, upper, reason = 60, 70, 'MOM approximate 60-70; conservative scenario value'
    return {'room':room, 'capacity_assumed':value, 'capacity_upper_assumed':upper,
            'capacity_verified':False, 'basis':reason, 'room_type':'unknown',
            'small_first_floor_exception_unresolved':bool(re.fullmatch(r'1\d\d', room)) and room not in {'101','105','165'}}


def main():
    sources = [(p, json.loads(p.read_text(encoding='utf-8'))) for p in sorted((ROOT/'datasets/bits').glob('*/dataset.json'))]
    labels = sorted({s['instructor_raw'].strip().casefold() for _,d in sources for s in d['sections']
                     if s['instructor_raw'].strip() and 'tba' not in s['instructor_raw'].casefold()
                     and s['instructor_raw'].casefold() != 'lab instructor'})
    ids = {label:f'T{n:04}' for n,label in enumerate(labels,1)}
    summary = []
    for _, data in sources:
        out = ROOT/'datasets/working'/data['semester']
        out.mkdir(parents=True, exist_ok=True)
        sections = []
        for s in data['sections']:
            room = re.sub(r'\s+', '', s['room']).upper()
            room = room if re.fullmatch(r'[A-Z]*\d+[A-Z]?|MG', room) else ''
            # Flags are controlled codes, never source text containing names.
            sections.append({k:s[k] for k in ['record_id','section_id','course_id','course_code','component','section_number','review_flags']} |
                            {'teacher_label_id':ids.get(s['instructor_raw'].strip().casefold(), 'UNKNOWN'),
                             'room':room, 'enrolment':'',
                             'section_capacity_assumed':capacity(room)['capacity_assumed'] if room else '',
                             'teacher_identity_status':'one_teacher_per_section_source_label_needs_reconciliation'})
        by_id = {s['record_id']:s for s in sections}
        timetable = []
        for p in data['occupied_periods']:
            s = by_id[p['record_id']]
            timetable.append(s | {k:p[k] for k in ['day','period','start','end']})
        rooms = [capacity(room) for room in sorted({s['room'] for s in sections if s['room']})]
        conflicts = []
        for resource in ['room', 'teacher_label_id']:
            groups = defaultdict(list)
            for t in timetable:
                if t[resource] and t[resource] != 'UNKNOWN': groups[(t[resource],t['day'],t['period'])].append(t)
            for (key, day, period), rows in groups.items():
                for a,b in itertools.combinations(rows,2):
                    if a['section_id'] == b['section_id']: continue
                    conflicts.append({'resource_type':resource, 'resource':key,'day':day,'period':period,
                                      'record_a':a['record_id'],'record_b':b['record_id'],
                                      'course_a':a['course_code'],'course_b':b['course_code'],
                                      'status':'candidate_check_cross_listing_and_extraction'})
        write(out/'sections.csv',sections,list(sections[0]))
        write(out/'teacher_weekly_timetable.csv', timetable, list(timetable[0]))
        write(out/'room_capacity_assumptions.csv',rooms,list(rooms[0]))
        write(out/'candidate_conflicts.csv',conflicts,['resource_type','resource','day','period','record_a','record_b','course_a','course_b','status'])
        write(out/'student_assignments_template.csv',[],['student_id','course_code','component','section_id','record_id'])
        write(out/'room_availability_template.csv',[],['room','day','start','end','available','equipment','source'])
        write(out/'lab_capacity_policy.csv',[{'room_type':'confirmed_lab_only','capacity_assumed':60,'basis':'17 Nov MOM approximate 60-70; conservative 60; named room exceptions override'}],['room_type','capacity_assumed','basis'])
        summary.append({'semester':data['semester'],'section_rows':len(sections),'teacher_period_rows':len(timetable),'rooms':len(rooms),'candidate_conflict_pairs':len(conflicts)})
    (ROOT/'datasets/working/summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
