"""Rail dimensional invariants and regeneration of declared variants."""
from contextlib import chdir
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from shapely.geometry import Polygon

import working_oomp_populate
from working_rail import dimensions, outline


class RailTests(unittest.TestCase):
    def test_population_import_does_not_start_webserver(self):
        subprocess.run([sys.executable, "-c", "import sys; import working_oomp_populate; assert 'webserver.app' not in sys.modules"], check=True, capture_output=True)

    def test_agreed_section_and_oobb_lengths(self):
        for height, length in ((1, 14), (3, 44), (5, 74), (10, 149), (15, 224)):
            d = dimensions(height=height)
            self.assertEqual(d["width_mm"], 14)
            self.assertEqual(d["length_mm"], length)
            self.assertEqual(d["body_height"], 19.5)
            self.assertEqual(d["groove_floor"], 13.5)
            self.assertEqual(d["hole_centre_height"], 7.5)
            self.assertEqual(d["web"], 3)
            self.assertEqual(d["corner_radius"], 7)
            self.assertTrue(Polygon(outline(height=height)).is_valid)

    def test_print_allowance_preserves_full_web(self):
        d = dimensions(mode="3dpr")
        self.assertEqual(d["hole_diameter_actual"], 6.5)
        self.assertEqual(d["body_height"], 19.75)
        self.assertEqual(d["groove_floor"] - d["hole_centre_height"] - d["hole_diameter_actual"] / 2, 3)
        d = dimensions(mode="3dpr", hole_diameter_print=6.2)
        self.assertAlmostEqual(d["body_height"], 19.6)

    def test_depth_is_editable_and_walls_are_tangent(self):
        for depth in (4, 6, 8):
            d = dimensions(groove_depth=depth)
            self.assertEqual(d["body_height"], 13.5 + depth)
            dx = d["tangent_x"]
            dz = d["tangent_z"] - d["groove_centre"]
            self.assertAlmostEqual(math.hypot(dx, dz), d["groove_radius"])
            wall_x = d["groove_mouth"] / 2 - dx
            wall_z = d["body_height"] - d["tangent_z"]
            self.assertAlmostEqual(dx * wall_x + dz * wall_z, 0)

    def test_population_regenerates_standard_and_taller_full_ids_and_custom_depth(self):
        with TemporaryDirectory() as temporary, chdir(temporary):
            working_oomp_populate.main(groove_depth=4)
            files = sorted(Path("parts_source").glob("*rail_length*/working.yaml"))
            self.assertEqual(len(files), 30)
            filament_lengths=[]
            for path in files:
                import yaml
                details = yaml.safe_load(path.read_text())["oobb_details"]
                width,height=details["width"],details["height"]
                expected=f"oopp_part_wheel_rail_threaded_rod_rail_length_{width}_width_{height}_height"
                if details.get("track_family")=="filament_reel":
                    expected+="_filament_reel_64_mm_track_spacing"
                    self.assertEqual(details["track_spacing"],64)
                    if details.get("side_hole_layout")!="all": filament_lengths.append(height)
                if details.get("side_hole_layout")=="all": expected+="_32d5_mm_depth"
                self.assertEqual(path.parent.name,expected)
                self.assertEqual(details["groove_depth"], 4)
                self.assertEqual(details["depth"], 32.5 if details.get("side_hole_layout")=="all" else 17.5)
                self.assertEqual(details["oobb_name"], "rail_length")
            self.assertEqual(sorted(filament_lengths),[1,3,5,10,15])

    def test_paired_rails_match_corner_gauge_and_skip_end_side_rows(self):
        for width,gauge in ((1,60),(4,60),(4,64)):
            for height,rows in ((1,[]),(3,[0]),(5,[-15,0,15]),(10,[(i-4.5)*15 for i in range(1,9)]),(15,[(i-7)*15 for i in range(1,14)])):
                d=dimensions(width=width,height=height,track_spacing=gauge)
                self.assertEqual(d["side_hole_rows"],rows)
                self.assertEqual(d["rail_width_mm"],14)
                if width==4:
                    self.assertEqual(d["rail_centres"],[-gauge/2,gauge/2])
                    self.assertEqual(d["width_mm"],gauge+14)
                    self.assertEqual(d["track_spacing"],gauge)
                    self.assertEqual(d["beam_rows"],[-(height-1)*15/2])
                    self.assertEqual(len(d["beam_holes"]),3)
                    for x,y in d["beam_holes"]:
                        self.assertEqual(x%15,0)
                        self.assertEqual((y+(height-1)*15/2)%15,0)

    def test_invalid_profiles_fail_before_cad_generation(self):
        for overrides in ({"groove_mouth": 15}, {"corner_radius": 8}, {"hole_diameter": 20}, {"groove_depth": -1}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                dimensions(**overrides)
