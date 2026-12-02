import unittest
from audit_timetable import biology_alias, classify
from improved_optimizer import Model, shifted, overlaps, interval, greedy_incumbent
from final_optimizer import cch
from freeze_room import synthetic


class TimetableModelTests(unittest.TestCase):
    def test_integrality_and_resource_conflict(self):
        model=Model()
        a,b=model.var(cost=-3),model.var(cost=-2)
        model.constrain({a:1,b:1},upper=1)
        result=model.solve(5)
        self.assertEqual(result.status,0)
        self.assertEqual(tuple(round(v) for v in result.x),(1,0))

    def test_pattern_and_friday_limit(self):
        self.assertEqual(shifted([("Monday",2),("Friday",2)],2),(("Monday",4),("Friday",4)))
        self.assertEqual(shifted([("Monday",2),("Friday",4)],2),())

    def test_consultation_intervals(self):
        self.assertTrue(overlaps(("Monday",2),"Monday",450))
        self.assertFalse(overlaps(("Monday",2),"Monday",555))

    def test_published_periods_and_no_one_period_consultation(self):
        self.assertEqual(interval(("Monday",9)),("Monday",890,940))
        self.assertEqual(interval(("Friday",5)),("Friday",670,720))
        busy={interval((day,p)) for day in ("Monday","Tuesday","Wednesday","Thursday","Friday")
              for p in range(1,6 if day=="Friday" else 10) if not (day=="Friday" and p==5)}
        self.assertIsNone(cch(busy))

    def test_room_swap_beats_sequential_greedy(self):
        greedy,exact=synthetic()
        self.assertEqual((greedy["unused"],exact["unused"]),(40,10))
        self.assertEqual((greedy["moved"],exact["moved"]),(1,2))

    def test_greedy_cannot_partially_commit_a_cohort(self):
        section={"record_id":"S1","component":"L"}
        slot=(("Monday",1),)
        options=[(0,"C1",section,"F1","101",0,slot,2)]
        target=[("C1",None,[]),("C1",None,[])]
        result=greedy_incumbent(options,target,["C1"],{"101":60},80,{"C1":0},{"C1":1},3,{"C1":"101"},(3,2,1))
        self.assertEqual(result.x,[0,0,0])

    def test_reviewed_cross_listing_requires_exact_signature(self):
        a=dict(room="306",slots=[("Monday",1)],canonical=["F01"],component="P",course_code="BIO F101",section_id="a")
        b=a|dict(course_code="BIO F110",section_id="b")
        self.assertTrue(biology_alias(a,b))
        self.assertEqual(classify(a,b),"biology_parallel_listing")
        self.assertFalse(biology_alias(a,b|{"canonical":["F02"]}))
