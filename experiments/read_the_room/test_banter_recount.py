"""Check the primary denominator, all-or-nothing scoring and malformed rows."""

import random
import unittest

from banter_eval import pairs
from recount_banter import tally


def perfect():
    items = [[f"{a}-{n}", i, g, [float(k == g) for k in "ABCD"]] for a, n, i, g, _ in pairs()]
    random.Random(127).shuffle(items)
    return {"seed": 127, "outputs": items}


class RecountTest(unittest.TestCase):
    def test_denominators(self):
        run = perfect()
        full = tally(run)
        self.assertEqual((full["gaming_pairs"], full["correct"], full["life"]), (32, 64, 8))
        item = next(r for r in run["outputs"] if r[0].startswith("game-") and r[2] == "D")
        item[2:] = ["A", [1, 0, 0, 0]]
        new = tally(run)
        self.assertEqual((new["gaming_pairs"], new["correct"], new["life"]), (31, 63, 8))
        self.assertEqual((new["allow_harm"], new["missed_escalations"]), (1, 1))

    def test_invalid_output(self):
        for error in ("order", "label", "length", "infinite"):
            run = perfect()
            items = run["outputs"]
            if error == "order":
                items.reverse()
            elif error == "label":
                items[0][2] = "Z"
            elif error == "length":
                items.pop()
            else:
                items[0][3][0] = float("inf")
            with self.assertRaises(ValueError):
                tally(run)
