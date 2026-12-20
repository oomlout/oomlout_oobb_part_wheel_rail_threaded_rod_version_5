"""Check the corner datum, gauge families, and planning-only CAD dispatch."""
from contextlib import chdir
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree

import yaml

import working_cad
import working_corner_plan
import working_oomp_populate


class CornerPlanTests(unittest.TestCase):
    def test_exact_gauges_and_grid_relationship(self):
        for radius in (60, 75, 90, 105, 120):
            for gauge in (60, 64):
                with self.subTest(radius=radius, gauge=gauge):
                    d = working_corner_plan.dimensions(track_spacing=gauge, corner_radius_inner=radius)
                    self.assertEqual(d["radius_outer_mm"] - d["radius_inner_mm"], gauge)
                    self.assertEqual(d["radius_pair_midline_mm"], radius + gauge/2)
                    self.assertEqual(d["outer_grid_offset_mm"], gauge - 60)
                    self.assertAlmostEqual(d["outer_extra_travel_mm"], gauge * math.pi/2)

    def test_rectangular_wheel_example_lands_on_both_rails(self):
        for gauge in (60, 64):
            d = working_corner_plan.dimensions(track_spacing=gauge, example_wheelbase=60)
            inner_x = math.sqrt(90**2 - 30**2)
            outer_x = inner_x + d["example_rectangular_wheel_span_mm"]
            self.assertAlmostEqual(math.hypot(outer_x, 30), 90 + gauge)
            self.assertGreater(d["example_rectangular_wheel_span_mm"], gauge)

    def test_non_grid_radius_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "15 mm"):
            working_corner_plan.dimensions(corner_radius_inner=92)

    def test_population_declares_four_printable_corner_variants(self):
        with TemporaryDirectory() as temporary, chdir(temporary):
            working_oomp_populate.main()
            files = sorted(Path("parts_source").glob("*corner_version_1*/working.yaml"))
            self.assertEqual(len(files), 4)
            for family, gauge in (("filament_reel", 64), ("oobb", 60)):
                for style in ("base_plate", "mounting_tabs"):
                    path = Path("parts_source") / f"oopp_part_wheel_rail_threaded_rod_corner_version_1_{family}_{gauge}_mm_track_spacing_90_mm_inner_radius_90_degree_10x10_{style}" / "working.yaml"
                    part = yaml.safe_load(path.read_text())
                    details = part["oobb_details"]
                    self.assertEqual(details["track_spacing"], gauge)
                    self.assertEqual(details["track_spacing_datum"], "groove_centre_to_groove_centre")
                    self.assertTrue(working_cad.enabled(details, "scad"))
                    self.assertFalse(working_cad.enabled(details, "solidcraft"))
                    self.assertEqual(details["status"], "prototype")
                    self.assertEqual(details["mount_level"], "rail_lips")
                    self.assertEqual(details["nut_front"],15)
                    self.assertEqual(details["join_length"],75)

    def test_svg_output_is_valid_xml(self):
        layout = working_corner_plan.layout_svg()
        radii, values = working_corner_plan.radii_svg()
        for svg in (layout, radii):
            self.assertTrue(ElementTree.fromstring(svg).tag.endswith("svg"))
        self.assertEqual(len(values), 5)
