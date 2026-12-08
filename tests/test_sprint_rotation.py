import unittest

import pandas as pd

from research.sprints.s04_rotation import features


def ts(s):
    return pd.Timestamp(s, tz="UTC")


class RotationFeatures(unittest.TestCase):
    def test_window_and_rest_are_point_in_time(self):
        m = pd.DataFrame({"season": "2026-27", "gameweek": [10, 11], "match_id": ["a-prem-1", "b-prem-2"],
                          "kickoff": [ts("2026-11-01 15:00"), ts("2026-11-08 15:00")], "league": [True, True]})
        p = pd.DataFrame({
            "season": "2026-27", "player_id": [7, 7, 7, 7],
            "match_id": ["old-prem", "a-prem-1", "cl-champions-x", "b-prem-2"],
            "minutes_played": [90.0, 90.0, 60.0, 90.0],
            "kickoff": [ts("2026-10-10 15:00"), ts("2026-11-01 15:00"), ts("2026-11-05 20:00"), ts("2026-11-08 15:00")],
            "league": [True, True, False, True]})
        f = features(m, p).set_index("origin")
        g11 = f.loc[11]
        self.assertEqual(g11["rot_all_min14"], 150.0)        # GW10 league game + midweek cup game; not GW11 itself
        self.assertEqual(g11["rot_cup_min14"], 60.0)
        self.assertEqual(g11["rot_cup_squad14"], 1)
        self.assertAlmostEqual(g11["rot_rest"], 2 + 19 / 24, places=4)
        self.assertEqual(f.loc[10]["rot_all_min14"], 0.0)    # the 10 Oct game is outside GW10's 14-day window


if __name__ == "__main__":
    unittest.main()
