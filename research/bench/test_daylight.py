"""Adversarially change a held-out label. Parameters must remain identical."""

import unittest
from unittest.mock import patch
import numpy as np
import daylight as d


class DaylightTests(unittest.TestCase):
    def test_outer_isolation(self):
        for excluded in ([0], [2, 3, 4, 5]):
            before = d.train_model(excluded)
            held = np.logical_or.reduce([d.MASKS[i] for i in excluded])
            targets = [np.where(held, 10000, q) for q in d.DELTAS]
            with patch.object(d, "DELTAS", targets), patch.object(
                d, "VALID", d.VALID ^ held
            ):
                self.assertEqual(before, d.train_model(excluded))

    def test_scores(self):
        result = d.evaluate()
        self.assertEqual(len(result["groups"]), 6)
        self.assertEqual(result["total"]["hue"], 448)
        self.assertEqual(sum(q["n"] for q in result["stress"]["photos"]), 1035)
        self.assertFalse(d.regression(result))
        required = [
            p["percent"][k] for p in result["photos"] for k in ("scene", "device")
        ]
        required.extend(
            p["percent"][k]
            for p in result["stress"]["photos"]
            for k in ("scene", "protect")
        )
        self.assertEqual(result["passed"], bool(np.all(np.asarray(required) < 1)))
        result["total"]["percent"]["device"][0] += 5
        self.assertTrue(d.regression(result))


if __name__ == "__main__":
    unittest.main()
