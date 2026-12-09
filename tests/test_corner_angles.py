"""Sector footprint and rolling-mismatch invariants."""
import math
import unittest

from working_corner_angles import geometry


class CornerAngleTests(unittest.TestCase):
    def test_angle_changes_total_travel_but_not_local_mismatch(self):
        for gauge in (60, 64):
            a = geometry(spacing=gauge, angle_degrees=90)
            b = geometry(spacing=gauge, angle_degrees=22.5)
            self.assertAlmostEqual(a["extra_outer_arc_travel_mm"], b["extra_outer_arc_travel_mm"] * 4)
            self.assertEqual(a["per_tyre_midline_mismatch"], b["per_tyre_midline_mismatch"])
            self.assertEqual(a["outer_inner_speed_ratio"], b["outer_inner_speed_ratio"])

    def test_real_plate_fit_includes_rail_bodies_and_tangents(self):
        for gauge, expected in ((60, [146.3420067, 97.4763204]), (64, [147.8727405, 101.4763204])):
            old = geometry(spacing=gauge, angle_degrees=90)
            self.assertFalse(old["fits_outline_only"])
            d = geometry(spacing=gauge, radius_inner=240, tangent_in=15, tangent_out=15)
            self.assertTrue(d["fits_outline_only"])
            self.assertEqual(d["plate_mm"], 149)
            for actual, wanted in zip(d["footprint_mm"], expected):
                self.assertAlmostEqual(actual, wanted, places=6)

    def test_budget_rounds_up_and_meets_the_declared_criterion(self):
        for gauge, expected in ((60, 570), (64, 615)):
            d = geometry(spacing=gauge, target_mismatch=.05)
            radius = d["target_inner_radius_rounded_to_grid_mm"]
            self.assertEqual(radius, expected)
            self.assertLessEqual(gauge/(2*(radius+gauge/2)), .05)
            self.assertGreater(gauge/(2*(radius-15+gauge/2)), .05)

    def test_footprint_contains_sampled_rail_edges(self):
        for angle in (22.5, 45, 90):
            d = geometry(angle_degrees=angle, tangent_in=15, tangent_out=15)
            xmin, ymin, xmax, ymax = d["bounds_mm"]
            for radius in (d["radius_inner_mm"]-7, d["radius_inner_mm"]+7,
                           d["radius_outer_mm"]-7, d["radius_outer_mm"]+7):
                for i in range(101):
                    t = math.radians(angle)*i/100
                    x, y = radius*math.sin(t), d["radius_midline_mm"]-radius*math.cos(t)
                    self.assertLessEqual(xmin-1e-9, x)
                    self.assertLessEqual(x, xmax+1e-9)
                    self.assertLessEqual(ymin-1e-9, y)
                    self.assertLessEqual(y, ymax+1e-9)
