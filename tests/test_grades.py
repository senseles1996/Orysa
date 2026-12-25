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

    def test_rec709_primaries_need_no_matrix_and_the_toe_differs(self):
        for light in (0.0, 0.01, 0.18, 0.5, 1.0):
            self.assertAlmostEqual(grades.rec709_to_linear(grades.linear_to_rec709(light)), light, places=5)
            self.assertAlmostEqual(grades.srgb_to_linear(grades.linear_to_srgb(light)), light, places=5)
        # На 1% світла Rec. 709 ще в лінійному хвості, sRGB вже на степеневій кривій.
        self.assertNotAlmostEqual(grades.linear_to_rec709(0.01), grades.linear_to_srgb(0.01), places=3)
        self.assertGreater(grades.linear_to_srgb(0.01), grades.linear_to_rec709(0.01))

    def test_svg_grades_in_linear_light(self):
        svg = grades.grade_svg()
        self.assertIn('color-interpolation-filters="linearRGB"', svg)
        self.assertNotIn('color-interpolation-filters="sRGB"', svg)
        svg = grades.grade_svg()
        night = grades.GRADES["night"]
        self.assertIn('id="grade-night"', svg)
        self.assertIn('type="linear"', svg)
        self.assertIn('type="gamma"', svg)
        self.assertIn(f'values="{night["sat"]}"', svg)
        self.assertNotIn("<script", svg)


if __name__ == "__main__":
    unittest.main()
