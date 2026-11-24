"""Exact branch-and-bound implementation of a binary assignment model. Python 3.10+."""
import argparse
import copy
import csv
import json
import time
from pathlib import Path


def validate(data):
    assert data['slots'] and data['rooms'], 'Slots and rooms must be nonempty'
    ids = [c['id'] for c in data['courses']]
    assert len(ids) == len(set(ids)), 'Course IDs must be unique'
    assert all(v > 0 for v in data['rooms'].values()), 'Capacities must be positive'
    for c in data['courses']:
        assert c['students'] > 0 and c['instructors'], 'Invalid course'
        assert len(c['slot_cost']) == len(data['slots']), 'One cost per slot required'
        assert all(v >= 0 for v in c['slot_cost']), 'Costs must be nonnegative'
        assert all(i in data['instructors'] for i in c['instructors']), 'Unknown instructor'


def candidates(data, c):
    return sorted((c['slot_cost'][t], t, r, i)
                  for t in range(len(data['slots']))
                  for r, capacity in data['rooms'].items() if capacity >= c['students']
                  for i in c['instructors']
                  if t not in data['instructors'][i]['unavailable'])


def compatible(c, option, assigned, courses):
    _, t, r, i = option
    return all(t != other[1] or (r != other[2] and i != other[3]
               and c['cohort'] != courses[cid]['cohort'])
               for cid, other in assigned.items())


def check_solution(data, assigned):
    courses = {c['id']: c for c in data['courses']}
    assert set(assigned) == set(courses), 'Every course must be assigned exactly once'
    for cid, option in assigned.items():
        assert tuple(option) in candidates(data, courses[cid]), 'Invalid assignment'
        rest = {k: v for k, v in assigned.items() if k != cid}
        assert compatible(courses[cid], option, rest, courses), 'Hard constraint violation'
    return sum(o[0] for o in assigned.values())


def solve(data, baseline=False):
    validate(data)
    start = time.perf_counter()
    courses = {c['id']: c for c in data['courses']}
    options = {cid: candidates(data, c) for cid, c in courses.items()}
    best, best_cost, nodes = None, float('inf'), 0

    def visit(assigned, cost):
        nonlocal best, best_cost, nodes
        nodes += 1
        if len(assigned) == len(courses):
            if cost < best_cost:
                best, best_cost = dict(assigned), cost
            return baseline
        feasible = {cid: [o for o in options[cid] if compatible(courses[cid], o, assigned, courses)]
                    for cid in courses if cid not in assigned}
        if any(not v for v in feasible.values()):
            return False
        # Independent cheapest remaining assignments provide an admissible lower bound.
        if not baseline and cost + sum(v[0][0] for v in feasible.values()) >= best_cost:
            return False
        cid = next(iter(feasible)) if baseline else min(feasible, key=lambda k: (len(feasible[k]), k))
        choices = feasible[cid]
        if baseline:
            choices = sorted(choices, key=lambda o: (o[1], o[2], o[3]))
        for o in choices:
            assigned[cid] = o
            if visit(assigned, cost + o[0]):
                return True
            del assigned[cid]
        return False

    visit({}, 0)
    if best is not None:
        assert check_solution(data, best) == best_cost
    return {'status': ('feasible' if baseline else 'optimal') if best is not None else 'infeasible',
            'objective': best_cost if best is not None else None, 'assignments': best,
            'nodes': nodes, 'seconds': time.perf_counter() - start}


def experiments(data):
    reduced = copy.deepcopy(data)
    reduced['rooms']['R201'] = 50
    extra = copy.deepcopy(data)
    extra['rooms']['R301'] = 70
    return {'baseline': solve(data, True), 'optimized': solve(data),
            'extra_large_room': solve(extra), 'large_room_capacity_50': solve(reduced)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, default=Path(__file__).with_name('data.json'))
    p.add_argument('--output', type=Path, default=Path(__file__).parent / 'results')
    args = p.parse_args()
    data = json.loads(args.data.read_text())
    results = experiments(data)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'results.json').write_text(json.dumps(results, indent=2))
    for name, result in results.items():
        if result['assignments'] is None:
            continue
        with (args.output / f'{name}.csv').open('w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Course', 'Time', 'Room', 'Instructor', 'Penalty'])
            for cid, (cost, t, room, instructor) in sorted(result['assignments'].items()):
                writer.writerow([cid, data['slots'][t], room, instructor, cost])
    print(json.dumps({k: {x: v for x, v in r.items() if x != 'assignments'}
                      for k, r in results.items()}, indent=2))


if __name__ == '__main__':
    main()
