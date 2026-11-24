import unittest
from prepare_working_data import capacity


class CapacityAssumptionsTests(unittest.TestCase):
    def test_named_exceptions(self):
        for room, expected in [('219 A',10),('219B',20),('334',100),('332',50)]:
            self.assertEqual(capacity(room)['capacity_assumed'], expected)
            self.assertFalse(capacity(room)['capacity_verified'])

    def test_uncertain_rooms_remain_explicit(self):
        self.assertEqual(capacity('333')['capacity_upper_assumed'],70)
        self.assertFalse(capacity('101')['small_first_floor_exception_unresolved'])
        self.assertTrue(capacity('123')['small_first_floor_exception_unresolved'])
        self.assertEqual(capacity('123')['capacity_assumed'],30)
        self.assertEqual(capacity('105')['capacity_assumed'],60)
        self.assertEqual(capacity('165')['capacity_assumed'],60)
        self.assertEqual(capacity('101')['capacity_assumed'],60)


if __name__ == '__main__':
    unittest.main()
