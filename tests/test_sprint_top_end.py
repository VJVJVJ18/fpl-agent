import unittest

import pandas as pd

from research.sprints.s05_top_end import captain_table


class CaptainTable(unittest.TestCase):
    def test_top1_top3_and_bias_per_gameweek(self):
        rows = [{"season": "x", "origin": 1, "h": 0, "pred_m": p, "points": y}
                for p, y in [(9, 2), (8, 10), (7, 6)] + [(1, 1)] * 20]
        rows.append({"season": "x", "origin": 1, "h": 1, "pred_m": 99, "points": 0})   # later horizon ignored
        t = captain_table(pd.DataFrame(rows), "pred_m").iloc[0]
        self.assertEqual(t["cap"], 2)
        self.assertAlmostEqual(t["top3"], 6.0)
        self.assertAlmostEqual(t["bias20"], (9 + 8 + 7 + 17 - (2 + 10 + 6 + 17)) / 20)


if __name__ == "__main__":
    unittest.main()
