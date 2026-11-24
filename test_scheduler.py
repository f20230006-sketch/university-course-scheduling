import copy
import itertools
import json
import unittest
from pathlib import Path
from scheduler import candidates, check_solution, compatible, experiments, solve


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name('data.json').read_text())

    def test_results_and_constraints(self):
        r = experiments(self.data)
        self.assertEqual(r['optimized']['objective'], 2)
        self.assertEqual(check_solution(self.data, r['optimized']['assignments']), 2)
        self.assertLessEqual(r['optimized']['objective'], r['baseline']['objective'])
        self.assertEqual(r['large_room_capacity_50']['status'], 'infeasible')

    def test_exact_solver_matches_exhaustive_enumeration(self):
        # Independent enumeration of all assignments on a reduced three-course case.
        d = copy.deepcopy(self.data)
        d['courses'] = d['courses'][:3]
        best = float('inf')
        for combination in itertools.product(*(candidates(d, c) for c in d['courses'])):
            if all(a[1] != b[1] for a, b in itertools.combinations(combination, 2)):
                best = min(best, sum(o[0] for o in combination))
        self.assertEqual(solve(d)['objective'], best)

    def test_reject_conflicting_solution(self):
        result = solve(self.data)['assignments']
        result['Statistics'] = (1, 0, 'R101', 'I3')
        with self.assertRaises(AssertionError):
            check_solution(self.data, result)


if __name__ == '__main__':
    unittest.main()
