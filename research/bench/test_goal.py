"""Regression tests for the acceptance scale and the RGB-only lower bound."""

import unittest
import numpy as np
from run import meets_goal, minimum_l_error, percentage, evaluate


class GoalTests(unittest.TestCase):
    def test_strict_boundary(self):
        self.assertTrue(meets_goal(percentage([0.9999] * 4 + [1.7999])))
        for i, threshold in enumerate([1, 1, 1, 1, 1.8]):
            values = np.zeros(5)
            values[i] = threshold
            self.assertFalse(meets_goal(percentage(values)))
        self.assertFalse(meets_goal(percentage([np.nan] * 5)))

    def test_median_against_brute_force(self):
        # Photos have unequal sample counts and share an RGB key.
        x = np.array([[42, 42, 42]] * 5 + [[1, 1, 1]])
        y = np.array([10, 12, 20, 40, 50, 5])
        ids = np.array([0, 0, 0, 0, 1, 1])
        brute = min(
            (np.mean(abs(y[:4] - i)) + abs(y[4] - i) / 2) / 2 for i in range(101)
        )
        self.assertAlmostEqual(minimum_l_error(x, y, ids), brute)
        self.assertAlmostEqual(minimum_l_error(x, y, ids, True), 4.75)
        self.assertEqual(minimum_l_error(x, np.zeros(6), ids), 0)

    def test_fixture_bounds(self):
        r = evaluate()
        for g, expected in zip(
            r["groups"], [(0.33778284, 0.20888805), (1.93179620, 1.11201890)]
        ):
            self.assertAlmostEqual(g["global_l_floor"], expected[0], places=6)
            self.assertAlmostEqual(g["per_photo_l_floor"], expected[1], places=6)
            self.assertGreaterEqual(g["new"][2], g["global_l_floor"] - 1.0e-9)
        self.assertFalse(r["goal_met"])
        self.assertFalse(r["errors"])


if __name__ == "__main__":
    unittest.main()
