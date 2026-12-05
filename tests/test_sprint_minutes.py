import unittest

import pandas as pd

from research.sprints.s03_minutes import predict, rows


class MinutesRules(unittest.TestCase):
    def games(self, mins, starts):
        return pd.DataFrame({"season": "x", "element": 1, "gw": range(1, len(mins) + 1),
                             "minutes": mins, "starts": starts, "n": 1})

    def test_early_start_case_is_flagged_and_scored(self):
        g = self.games([90] * 6 + [45, 90], [1] * 8)
        r = rows(g)
        row = r[r["gw"] == 8].iloc[0]
        self.assertTrue(row["last_early"] and row["prev4_full"])
        self.assertAlmostEqual(predict(r[r["gw"] == 8], 0.0).iloc[0], 1 - 1 / row["w"], places=6)
        self.assertAlmostEqual(predict(r[r["gw"] == 8], 1.0).iloc[0], 1.0, places=6)

    def test_benched_game_is_not_an_early_start(self):
        r = rows(self.games([90] * 6 + [0, 90], [1] * 6 + [0, 1]))
        self.assertFalse(r[r["gw"] == 8].iloc[0]["last_early"])


if __name__ == "__main__":
    unittest.main()
