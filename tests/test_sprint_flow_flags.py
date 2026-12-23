import unittest

import numpy as np
import pandas as pd

from research.sprints.s06_flow_flags import at, auc, fall


class FlowFlags(unittest.TestCase):
    def test_fall_is_share_of_owners_lost(self):
        rows = pd.DataFrame({"selected_by_percent": [9.0], "transfers_in_event": [0], "transfers_out_event": [10]})
        f, net = fall(rows, total=100)                     # 9 owners now, 19 before: lost 10/19
        self.assertAlmostEqual(f.iloc[0], 1 - 9 / 19)
        self.assertEqual(net.iloc[0], -10)

    def test_snapshot_is_last_at_or_before(self):
        t = pd.to_datetime(["2026-12-01 10:00", "2026-12-01 12:00", "2026-12-01 14:00"], utc=True)
        s = pd.DataFrame({"fetched_at": t, "id": [1, 1, 1], "status": ["a", "d", "i"]})
        rows, when = at(s, pd.Timestamp("2026-12-01 13:00", tz="UTC"))
        self.assertEqual(rows.loc[1, "status"], "d")
        self.assertEqual(when, t[1])

    def test_auc(self):
        self.assertEqual(auc([3, 2, 1], [1, 0, 0]), 1.0)
        self.assertTrue(np.isnan(auc([1, 2], [0, 0])))


if __name__ == "__main__":
    unittest.main()
