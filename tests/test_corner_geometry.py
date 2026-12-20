"""Mechanical invariants of the four R90 printable corner declarations."""
import math
import unittest
from unittest.mock import patch

import oobb
from shapely.geometry import Polygon

from working_corner import dimensions, profile


class CornerGeometryTests(unittest.TestCase):
    def test_both_gauges_keep_the_rail_section_and_m6_nut_roof(self):
        for gauge in (60,64):
            for mode in ("true","3dpr"):
                d = dimensions(track_spacing=gauge,mode=mode,
                    nut_radius=oobb.gv("nut_radius_m6",mode),nut_depth=oobb.gv("nut_depth_m6",mode))
                self.assertEqual(d["radius_inner"],90)
                self.assertEqual(d["radius_outer"]-d["radius_inner"],gauge)
                self.assertEqual(d["groove_depth"],6)
                self.assertGreaterEqual(d["nut_roof"],.9)
                self.assertGreater(d["socket_depth"],d["nut_front"]+d["nut_depth"])
                self.assertEqual(d["nut_front"],15)
                self.assertEqual(d["join_length"],75)
                self.assertGreaterEqual(d["join_length"],d["nut_front"]+d["nut_depth"]+d["nut_rear_wall"])

    def test_rear_bearing_faces_clear_the_curve_and_perpendicular_blocks(self):
        for gauge in (60,64):
            for mode in ('true','3dpr'):
                d=dimensions(track_spacing=gauge,mode=mode)
                self.assertEqual(d['join_total_length'],80)
                self.assertEqual(d['join_total_length_inner'],65)
                self.assertEqual(d['edge_radius'],1.5)
                self.assertEqual(d['join_height'],d['body_height'])
                self.assertGreater(d['socket_depth'],d['join_total_length'])
                self.assertGreaterEqual(90-d['join_width']/2-d['join_total_length'],1)
                for face in d['rear_bearing_faces']:
                    self.assertGreaterEqual(face['curve_clearance'],1)
                self.assertEqual([j['total_length'] for j in d['joins']],[65,80,65,80])
                self.assertEqual([j['socket_depth'] for j in d['joins']],[75,90,75,90])
        for options in ({'join_length':60},{'join_length':90},{'socket_depth':80},{'join_length_inner':45},{'socket_depth_inner':65},{'edge_radius':2}):
            with self.subTest(options=options),self.assertRaises(ValueError): dimensions(**options)

    def test_minimal_version_has_four_braced_grid_holes_and_outside_tabs(self):
        for gauge in (60,64):
            d = dimensions(track_spacing=gauge,mount_style="mounting_tabs")
            self.assertEqual(d["mounting_holes"][:4],[[120,15],[15,120],[105,60],[60,105]])
            self.assertEqual(len(d["braces"]),4)
            self.assertGreaterEqual(len(d["outside_holes"]),2)
            self.assertGreaterEqual(len(d["inside_holes"]),2)
            self.assertEqual(d["base_mm"],149)
            for point in d["mounting_holes"]:
                self.assertTrue(all(value%15==0 for value in point))

    def test_full_plate_declares_all_one_hundred_grid_positions(self):
        d = dimensions(mount_style="base_plate")
        self.assertEqual(len(d["plate_holes"]),100)
        for point in ([0,0],[135,0],[0,135],[135,135],[60,60]):
            self.assertIn(point,d["plate_holes"])

    def test_trestles_stop_inside_the_rail_walls_and_tabs_are_rectangles(self):
        d=dimensions(mount_style="mounting_tabs")
        for brace in d["braces"]:
            for x,y in brace["points"]:
                self.assertGreaterEqual(math.hypot(x,y),90+7-d["brace_bond"]-.02)
                self.assertLessEqual(math.hypot(x,y),150-7+d["brace_bond"]+.02)
        for tab in d["tabs"]:
            self.assertEqual(tab["corner_radius"],7)
            self.assertEqual(tab["length"],15*tab["width_units"]-1)
            self.assertEqual(tab["width"],15*tab["height_units"]-1)

    def test_grouped_plates_embed_caps_and_keep_small_holes_in_material(self):
        from shapely.geometry import Point
        for gauge in (60,64):
            for style in ("mounting_tabs","base_plate"):
                d=dimensions(track_spacing=gauge,mount_style=style)
                grouped=[]
                self.assertLess(len(d["tabs"]),len(d["outside_holes"])+len(d["inside_holes"]))
                for tab in d["tabs"]:
                    polygon=Polygon(tab["points"])
                    grouped.extend(tab["holes"])
                    if tab["side"]=="outside":
                        self.assertLessEqual(max(tab["end_corner_radii"]),d["radius_outer"]+7-d["tab_end_overlap"])
                    else:
                        self.assertGreaterEqual(min(tab["end_corner_radii"]),d["radius_inner"]-7+d["tab_end_overlap"])
                    self.assertGreater(len(tab["m3_holes"]),0)
                    for hole in tab["m3_holes"]:
                        self.assertTrue(polygon.contains(Point(hole)))
                        self.assertGreaterEqual(polygon.boundary.distance(Point(hole)),1.8+d["m3_edge_wall"]-1e-6)
                        for m6 in d["mounting_holes"]+d["plate_holes"]:
                            self.assertGreaterEqual(math.dist(hole,m6),1.8+3.25+d["m3_hole_ligament"]-1e-6)
                self.assertCountEqual(grouped,d["outside_holes"]+d["inside_holes"])

    def test_revolve_profile_is_simple_and_has_no_duplicate_closing_edge(self):
        points = profile()
        self.assertTrue(Polygon(points).is_valid)
        self.assertGreater(math.dist(points[0],points[-1]),1e-6)
        for a,b in zip(points,points[1:]):
            self.assertGreater(math.dist(a,b),1e-6)

    def test_invalid_nut_or_angle_configuration_fails_early(self):
        for options in ({"corner_angle":22.5},{"corner_radius_inner":120},
                        {"nut_radius":8},{"nut_front":80},{"join_length":20},{"mount_style":"none"}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                dimensions(**options)

    def test_builder_uses_oobb_overhang_nut_and_long_rod_cutters(self):
        import working_scad
        thing=oobb.get_default_thing(type="corner_version_1")
        with patch.object(oobb,"append_full",wraps=oobb.append_full) as append:
            working_scad.get_corner_version_1(thing,corner_modes=["3dpr"],mount_style="mounting_tabs")
        ddict_nuts=[]
        ddict_rods=[]
        for call in append.call_args_list:
            if call.kwargs.get("shape")=="oobb_nut":
                ddict_nuts.append(call.kwargs)
            if call.kwargs.get("shape")=="cylinder" and call.kwargs.get("h",0)>60:
                ddict_rods.append(call.kwargs)
        self.assertEqual(len(ddict_nuts),4)
        self.assertTrue(all(item["overhang"] is True and item["depth"]==6.5 for item in ddict_nuts))
        self.assertEqual(len(ddict_rods),4)
