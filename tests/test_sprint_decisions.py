import unittest

import numpy as np

from research.sprints.s02_decisions import hac_t, pick


def plan(t, objective, ft, gain=None):
    hits = max(0, t - ft) * 4
    return {"n_transfers": t, "objective": objective, "hit_cost": hits,
            "next_ft": min(5, ft - t + 1) if t <= ft else 1, "gain_3gw": gain}


class PickRules(unittest.TestCase):
    def test_free_transfer_value_decides_roll_or_use(self):
        plans = [plan(0, 100.0, 1), plan(1, 101.0, 1)]
        self.assertEqual(pick(plans, 1, 0.5, 6)["n_transfers"], 1)   # 101 + 0.5 > 100 + 1.0
        self.assertEqual(pick(plans, 1, 2.5, 6)["n_transfers"], 0)   # 100 + 5.0 > 101 + 2.5

    def test_hit_needs_the_bar(self):
        plans = [plan(0, 100.0, 1), plan(1, 100.5, 1), plan(2, 110.0, 1, gain=5.0)]
        self.assertNotEqual(pick(plans, 1, 1.5, 6)["n_transfers"], 2)
        self.assertEqual(pick(plans, 1, 1.5, 4)["n_transfers"], 2)


class HacT(unittest.TestCase):
    def test_overlap_shrinks_t(self):
        rng = np.random.default_rng(0)
        x = np.repeat(rng.normal(0.5, 1, 40), 3)      # each value repeated: strongly overlapping windows
        naive = x.mean() / (x.std() / np.sqrt(len(x)))
        self.assertLess(hac_t(x, lag=3), naive)


if __name__ == "__main__":
    unittest.main()
