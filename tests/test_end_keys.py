"""The same below-bore key must fit every straight/curved rail end."""
import unittest
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
import yaml

from working_rail import dimensions
from working_corner import dimensions as corner_dimensions
from working_end_key import mating_samples,foot_profile,roof_height


class EndKeyTests(unittest.TestCase):
    def test_population_keys_single_paired_and_corner_parts(self):
        import working_oomp_populate
        with TemporaryDirectory() as folder,chdir(folder):
            working_oomp_populate.main()
            paths=list(Path("parts_source").glob("*/working.yaml"))
            self.assertEqual(len(paths),42)
            kits = [path for path in paths if '_track_kit_' in path.parent.name]
            self.assertEqual(len(kits), 1)
            self.assertEqual(len(yaml.safe_load(kits[0].read_bytes())["oobb_details"]["printed_pieces"]), 9)
            paths.remove(kits[0])
            for path in paths:
                d=yaml.safe_load(path.read_text())["oobb_details"]
                self.assertTrue(d["end_keys"])
                self.assertEqual(d["key_interface"],"rounded_foot_notch_female_start_male_finish")
                self.assertEqual(d["key_depth"],3.5)
                self.assertIs(d["run_solidcraft"],False)

    def test_all_sizes_share_the_same_interface_and_clear_the_bore(self):
        for mode in ("true","3dpr"):
            for width,gauge in ((1,60),(4,60),(4,64)):
                for height in (1,3,5,10,15):
                    d=dimensions(width=width,height=height,track_spacing=gauge,mode=mode)
                    self.assertEqual((d["key_width"],d["key_height"],d["key_depth"]),(14,3,3.5))
                    self.assertEqual(d["total_length_mm"],d["length_mm"]+3.5)
                    self.assertGreaterEqual(d["hole_centre_height"]-d["hole_diameter_actual"]/2-d["key_socket_top"],1)
                    for x,y,z in mating_samples(d):
                        self.assertLess(abs(x),d["key_socket_width"]/2)
                        self.assertLess(y,d["key_socket_depth"])
                        self.assertLess(z,d["key_socket_top"])

    def test_rounded_tongue_follows_the_actual_r7_underside(self):
        d=dimensions(mode='3dpr')
        profile=foot_profile(d)
        self.assertAlmostEqual(min(z for _,z in profile),0)
        for x,z in profile:
            self.assertAlmostEqual(x*x+(z-7)**2,49,places=8)
        self.assertGreater(max(x for x,_ in profile)-min(x for x,_ in profile),11)
        self.assertEqual(d['key_tip_height'],1)
        self.assertEqual(d['key_socket_width'],14.4)
        for _,along,z in mating_samples(d):
            self.assertLess(z,roof_height(d,along))

    def test_corner_socket_stops_before_the_nut_pocket(self):
        for mode in ("true","3dpr"):
            for gauge in (60,64):
                d=corner_dimensions(track_spacing=gauge,mode=mode)
                self.assertGreaterEqual(d["key_to_nut_wall"],.8-1e-8)
                self.assertEqual(d["bounds_min_xy"],[-7,-7])
                d=corner_dimensions(track_spacing=gauge,mode=mode,mount_style="mounting_tabs")
                self.assertEqual(d["bounds_min_xy"],[-3.5,0])

    def test_taller_keys_match_standard_when_the_running_grooves_are_level(self):
        for mode in ('true','3dpr'):
            for width,gauge in ((1,60),(4,60),(4,64)):
                for height in (1,3,5,10,15):
                    standard=dimensions(mode=mode,width=width,height=height,track_spacing=gauge)
                    taller=dimensions(mode=mode,width=width,height=height,track_spacing=gauge,
                        hole_centre_height=22.5,cross_hole_centre_height=7.5,side_hole_layout='all',key_z_offset=15)
                    lift=taller['groove_floor']-standard['groove_floor']
                    self.assertEqual(lift,15)
                    self.assertEqual(taller['key_bottom_height'],standard['key_bottom_height']+lift)
                    self.assertEqual(taller['key_socket_floor'],standard['key_socket_floor']+lift)
                    self.assertEqual(taller['key_socket_top_height'],standard['key_socket_top_height']+lift)
                    self.assertEqual(taller['hole_centre_height'],standard['hole_centre_height']+lift)
                    for standard_point,taller_point in zip(mating_samples(standard),mating_samples(taller)):
                        self.assertEqual(standard_point[:2],taller_point[:2])
                        self.assertAlmostEqual(standard_point[2]+lift,taller_point[2])
                    self.assertEqual(taller['key_z_offset'],15)
                    self.assertEqual(standard['key_z_offset'],0)

    def test_oversized_keys_fail_before_generation_and_can_be_disabled(self):
        for options in ({"key_width":16},{"key_height":4},{"key_depth":13}):
            with self.assertRaises(ValueError):
                dimensions(**options)
        with self.assertRaisesRegex(ValueError,"nut pocket"):
            corner_dimensions(nut_front=3,key_depth=3)
        self.assertEqual(dimensions(end_keys=False)["total_length_mm"],14)
