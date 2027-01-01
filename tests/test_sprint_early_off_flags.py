import unittest

from research.sprints.s08_early_off_flags import cases, wilson


class EarlyOffFlags(unittest.TestCase):
    def test_cases_keep_only_starters_under_60(self):
        g = {1: {"starts": 1, "minutes": 45}, 2: {"starts": 1, "minutes": 90}, 3: {"starts": 0, "minutes": 30},
             4: {"starts": 1, "minutes": 59}}
        nxt = {1: {"minutes": 90}, 4: {"minutes": 10}}
        df = cases(g, nxt).set_index("element")
        self.assertEqual(sorted(df.index), [1, 4])
        self.assertEqual(df.loc[1, "played60"], 1)
        self.assertEqual(df.loc[4, "played60"], 0)

    def test_wilson_interval_brackets_rate(self):
        lo, hi = wilson(21, 51)
        self.assertLess(lo, 21 / 51)
        self.assertGreater(hi, 21 / 51)


if __name__ == "__main__":
    unittest.main()
