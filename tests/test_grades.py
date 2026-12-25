"""ASC CDL: одна формула для стрічки, монтажу й студії."""

import os
import unittest

os.environ.setdefault("PBKDF2_ITERATIONS", "1000")

import grades


class GradeTest(unittest.TestCase):
    def test_identity_and_unknown_leave_the_color(self):
        gray = (0.4, 0.4, 0.4)
        self.assertEqual(grades.grade_rgb(gray, "missing"), gray)
        self.assertEqual(grades.grade_rgb((0.0, 0.5, 1.0), "none"), (0.0, 0.5, 1.0))

    def test_fade_lifts_black_and_night_cools_gray(self):
        black = grades.grade_rgb((0.0, 0.0, 0.0), "fade")
        self.assertGreater(black[0], 0.05)
        self.assertLess(black[0], 0.2)
        night = grades.grade_rgb((0.5, 0.5, 0.5), "night")
        self.assertGreater(night[2], night[0])

    def test_mono_drops_chroma(self):
        red = grades.grade_rgb((0.8, 0.2, 0.2), "mono")
        self.assertAlmostEqual(red[0], red[1], places=4)
        self.assertAlmostEqual(red[1], red[2], places=4)

    def test_svg_uses_the_same_steps(self):
        svg = grades.grade_svg()
        night = grades.GRADES["night"]
        self.assertIn('id="grade-night"', svg)
        self.assertIn('type="linear"', svg)
        self.assertIn('type="gamma"', svg)
        self.assertIn(f'values="{night["sat"]}"', svg)
        self.assertNotIn("<script", svg)


if __name__ == "__main__":
    unittest.main()
