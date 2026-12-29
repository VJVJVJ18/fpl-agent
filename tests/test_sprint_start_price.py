import unittest

import pandas as pd

from research.sprints.s07_start_price import add_start_price


class StartPrice(unittest.TestCase):
    def test_start_price_strips_crowd_price_changes(self):
        P = pd.DataFrame({"element": [1, 1, 2], "gw": [5, 6, 5], "value": [62.0, 63.0, 45.0],
                          "value_chg": [2.0, 3.0, 0.0]})
        out = add_start_price(P)
        self.assertEqual(out["value_start"].tolist(), [60.0, 60.0, 45.0])
        self.assertEqual(out["value"].tolist(), [62.0, 63.0, 45.0])   # existing columns untouched
        self.assertNotIn("value_start", P.columns)                     # input not modified


if __name__ == "__main__":
    unittest.main()
