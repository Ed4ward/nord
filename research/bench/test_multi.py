"""Run once per version. Check scene isolation and strict thresholds."""

import unittest
import numpy as np
import multi as m


class MultiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.indices = m.trials()

    def test_leave_publisher_out(self):
        for pub in {p["publication"] for p in m.PHOTOS}:
            held = [p["publication"] == pub for p in m.PHOTOS]
            changed = self.metrics.copy()
            changed[held] = np.nan
            self.assertEqual(
                m.choose(self.metrics, self.indices, pub),
                m.choose(changed, self.indices, pub),
            )
            self.assertTrue(
                set(
                    p["target"] for p in m.PHOTOS if p["publication"] == pub
                ).isdisjoint(p["target"] for p in m.PHOTOS if p["publication"] != pub)
            )

    def test_goal(self):
        r = m.evaluate((self.metrics, self.indices))
        self.assertFalse(m.regression(r))
        self.assertEqual((r["total"]["n"], r["total"]["hue"]), (4744, 2027))
        self.assertEqual(len(r["brands"]), 7)
        for suite in [r, *r["legacy"]]:
            for row in [
                suite["total"],
                *suite["groups"],
                *suite["photos"],
                *suite["brands"],
                *suite["sources"],
            ]:
                for key in ("new", "published", "browser"):
                    row["percent"][key] = [0.99999] * 5
        self.assertTrue(m.accepted(r))
        r["photos"][0]["percent"]["new"][4] = 1.0
        self.assertFalse(m.accepted(r))
        r["total"]["percent"]["new"][0] = 99
        self.assertTrue(m.regression(r))


if __name__ == "__main__":
    unittest.main()
