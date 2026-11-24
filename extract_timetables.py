"""Extract supplied BITS PDFs without inventing missing registration/capacity data."""
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
import pdfplumber

ROOT = Path(__file__).parent
SOURCES = [
    ('2026-27_sem1', '2026-27- I Semester TIMETABLE - FD.pdf', [78, 127, 345, 378, 409, 434, 549, 583, 637]),
    ('2025-26_sem2', 'FD Timetable_second Semester 2025-26_20 08 2025.pdf', [50, 89, 305, 350, 350, 374, 619, 650, 708]),
    ('2025-26_sem1', 'FD Timetable_First Semester 2025-26_20 08 2025.pdf', [90, 146, 323, 378, 378, 404, 564, 613, 692]),
]
DAY = {'M': 'Monday', 'T': 'Tuesday', 'W': 'Wednesday', 'Th': 'Thursday', 'F': 'Friday'}


def write_csv(path, rows, fields):
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def extract(semester, filename, b):
    source = Path('C:/Users/yuvar/Downloads') / filename
    out = ROOT / 'datasets' / 'bits' / semester
    out.mkdir(parents=True, exist_ok=True)
    courses, sections, periods, review, raw = [], [], [], [], []
    course = None
    component = 'L'
    with pdfplumber.open(source) as pdf:
        for page_no, page in enumerate(pdf.pages, 1):
            # Cluster text by baseline, preserving column positions for continuation rows.
            lines = []
            for word in sorted(page.extract_words(), key=lambda w: (w['top'], w['x0'])):
                match = next((line for line in reversed(lines[-3:]) if abs(line[0] - word['top']) < 2), None)
                if match is None:
                    lines.append([word['top'], [word]])
                else:
                    match[1].append(word)
            for _, words in lines:
                words.sort(key=lambda w: w['x0'])
                text = ' '.join(w['text'] for w in words)
                raw.append({'page': page_no, 'text': text})
                if text.strip() in ('LEGEND', 'Column No. Explanation'):
                    break
                def cell(lo, hi):
                    return ' '.join(w['text'] for w in words if lo <= w['x0'] < hi).strip()
                cid = cell(0, b[0])
                code = cell(b[0], b[1])
                title = cell(b[1], b[2])
                sec = cell(b[4], b[5])
                inst = cell(b[5], b[6])
                room = cell(b[6], b[7])
                times = cell(b[7], b[8])
                provenance = {'source_file': filename, 'page': page_no, 'raw_text': text}
                if re.search(r'\b[A-Z]\d{3}\b', code) and not re.search('COURSE', code):
                    course = {'course_id': cid if re.fullmatch(r'\d{3,5}', cid) else 'MISSING_ID_' + code.replace(' ', '_'), 'course_code': code, 'title': title,
                              'credits_raw': cell(b[2], b[3]), **provenance}
                    courses.append(course)
                    component = 'L'
                if title.lower().startswith('lecture'):
                    component = 'L'
                if title.lower().startswith('practical'):
                    component = 'P'
                explicit_type = cell(b[3], b[4])
                m = re.fullmatch(r'([LPT])?\s*(\d+)', sec)
                if m and course:
                    kind = m[1] or (explicit_type if explicit_type in ('L', 'P', 'T') else component)
                    component = kind
                    sid = f"{course['course_id']}_{kind}{m[2]}"
                    flags = []
                    if not inst or 'TBA' in inst.upper() or inst.lower() == 'lab instructor': flags.append('instructor_missing_or_placeholder')
                    if not room or room.upper() == 'TBA': flags.append('room_missing_or_placeholder')
                    elif not re.fullmatch(r'[A-Za-z]*\d+[A-Za-z]?|MG|\d+ [AB]', room): flags.append('room_label_needs_review')
                    if title.lower().startswith(('lecture-', 'practical-')): flags.append('named_subcomponent')
                    if course['course_id'].startswith('MISSING_ID'): flags.append('course_id_missing_in_source')
                    tokens = list(re.finditer(r'(Th|M|T|W|F)([1-9]+)', times, re.I))
                    remainder = re.sub(r'(Th|M|T|W|F)[1-9]+', '', times, flags=re.I).strip()
                    if not tokens or remainder: flags.append('schedule_missing_or_unparsed')
                    record_id = f'{semester}_row{len(sections)+1:04}'
                    row = {'record_id': record_id, 'section_id': sid, 'course_id': course['course_id'], 'course_code': course['course_code'],
                           'component': kind, 'section_number': int(m[2]), 'instructor_raw': inst,
                           'room': room, 'schedule_raw': times, 'enrolment': '',
                           'review_flags': ';'.join(flags), **provenance}
                    sections.append(row)
                    for token in tokens:
                        day = token[1][0].upper() + token[1][1:].lower()
                        for digit in token[2]:
                            p = int(digit)
                            start = 450 + (p-1)*55
                            periods.append({'record_id': record_id, 'section_id': sid, 'course_code': course['course_code'],
                                            'day': DAY[day], 'period': p,
                                            'start': f'{start//60:02}:{start%60:02}',
                                            'end': f'{(start+50)//60:02}:{(start+50)%60:02}',
                                            'room': room, 'source_file': filename, 'page': page_no})
                            if day == 'F' and p > 5:
                                review.append({**provenance, 'reason': 'Friday period beyond published period 5'})
                    if flags: review.append({**provenance, 'reason': ';'.join(flags)})
                elif course and (times or (sec and re.search(r'\d', sec))) and not ('HOURS' in text or 'Period' in text or 'COURSE' in text):
                    review.append({**provenance, 'reason': 'Unparsed non-section row; check raw text'})
    counts = Counter(s['section_id'] for s in sections)
    for s in sections:
        if counts[s['section_id']] > 1:
            s['review_flags'] = (s['review_flags'] + ';repeated_section_key').strip(';')
            review.append({k:s[k] for k in ['source_file','page','raw_text']} | {'reason': 'Repeated section key: continuation or named subcomponent; retain source rows'})
    # Keep raw faculty strings: splitting commas/ampersands would falsely assert identities.
    rooms = [{'room': room, 'capacity': '', 'room_type': ''} for room in sorted({r['room'] for r in sections if r['room'] and r['room'].upper() != 'TBA'})]
    instructors = [{'instructor_raw': i, 'canonical_instructor_id': '', 'availability_known': False} for i in sorted({r['instructor_raw'] for r in sections if r['instructor_raw']})]
    for name, rows, fields in [
        ('courses', courses, ['course_id','course_code','title','credits_raw','source_file','page','raw_text']),
        ('sections', sections, ['record_id','section_id','course_id','course_code','component','section_number','instructor_raw','room','schedule_raw','enrolment','review_flags','source_file','page','raw_text']),
        ('occupied_periods', periods, ['record_id','section_id','course_code','day','period','start','end','room','source_file','page']),
        ('rooms', rooms, ['room','capacity','room_type']),
        ('instructor_labels', instructors, ['instructor_raw','canonical_instructor_id','availability_known']),
        ('review', review, ['source_file','page','reason','raw_text']),
        ('raw_lines', raw, ['page','text'])]:
        write_csv(out / f'{name}.csv', rows, fields)
    data = {'semester': semester, 'source_file': filename, 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'courses': courses, 'sections': sections, 'occupied_periods': periods, 'rooms': rooms,
            'instructor_labels': instructors, 'review': review}
    (out / 'dataset.json').write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    (out / 'source_text.txt').write_text('\n'.join(f"[page {r['page']}] {r['text']}" for r in raw), encoding='utf-8')
    return {'semester': semester, 'courses': len(courses), 'section_rows': len(sections), 'occupied_period_rows': len(periods), 'room_labels': len(rooms), 'review_rows': len(review)}


if __name__ == '__main__':
    summary = [extract(*s) for s in SOURCES]
    (ROOT / 'datasets/bits/summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
