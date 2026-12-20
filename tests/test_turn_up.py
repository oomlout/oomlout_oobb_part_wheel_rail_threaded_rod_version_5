"""Upturn geometry and its reference Bambu reel."""
from contextlib import chdir
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

import numpy as np
import trimesh
import yaml

from working_turn_up import dimensions, arc, at_end
from working_turn_publish import elevation


class UpturnTests(unittest.TestCase):
    def test_catalogue(self):
        import working_oomp_populate
        with TemporaryDirectory() as tmp,chdir(tmp):
            working_oomp_populate.main()
            root=Path('parts_source')
            ids=[v for v in (root/'catalogue.txt').read_text().splitlines() if '_rail_turn_up_' in v]
            self.assertEqual(len(ids),4)
            for angle in (45,90):
                for width in (1,4):
                    name=f'oopp_part_wheel_rail_threaded_rod_rail_turn_up_{width}_width_200_mm_diameter_{angle}_degree'
                    if width==4:
                        name+='_filament_reel_64_mm_track_spacing'
                    self.assertIn(name,ids)
                    details=yaml.safe_load((root/name/'working.yaml').read_text())['oobb_details']
                    d=dimensions(**details)
                    self.assertEqual((d['turn_angle'],d['width'],d['turn_diameter']),(angle,width,200))
                    self.assertEqual(d['rail_centres'],[-32,32] if width==4 else [0])
                    self.assertTrue(details['nut_overhang'])
                    ET.fromstring(elevation(d))

    def test_bambu_flange_including_chamfer(self):
        source=Path(__file__).resolve().parents[1]/'source_file/presentation/bambu_rsp001_working.stl'
        vertices=trimesh.load_mesh(source).vertices
        radius=np.linalg.norm(vertices[:,:2],axis=1)
        axial=vertices[:,2]-33.5
        d=dimensions(width=4,track_spacing=64)
        self.assertAlmostEqual(2*radius.max(),d['turn_diameter'],places=4)
        for x in d['rail_centres']:
            zone=(np.abs(axial-x)<7)&(radius>94)
            tread=axial[zone&(radius>99.999)]
            self.assertAlmostEqual(tread.mean(),x,places=4)
            self.assertAlmostEqual(np.ptp(tread),d['turn_tread'],places=4)
            # Check the rim on both sides, including the wider chamfered edges.
            root=d['groove_radius']
            delta=np.abs(axial[zone]-x)
            self.assertLess(delta.max(),d['tangent_x'])
            clearance=d['floor_radius']-root+np.sqrt(root**2-delta**2)-radius[zone]
            self.assertAlmostEqual(clearance.min(),0,places=4)
            self.assertGreater(clearance[delta>1.4].min(),.2)

    def test_end_tangents_and_reusable_diameter(self):
        for angle,diameter,extra in ((45,200,0),(90,200,0),(60,240,.3)):
            d=dimensions(turn_diameter=diameter,turn_angle=angle,turn_clearance=extra)
            self.assertAlmostEqual(d['floor_radius']-d['tread_lift'],diameter/2+extra)
            for z in (0,d['groove_floor'],d['body_height']):
                np.testing.assert_allclose(arc(d,0,z),at_end(d,False,d['turn_tangent'],z))
                np.testing.assert_allclose(arc(d,angle,z),at_end(d,True,d['turn_tangent'],z))
                tangent=np.subtract(at_end(d,True,0,z),at_end(d,True,1,z))
                np.testing.assert_allclose(tangent,[math.cos(math.radians(angle)),math.sin(math.radians(angle))],atol=1e-10)

    def test_mounts_and_keys(self):
        for angle in (45,90):
            for mode in ('true','3dpr'):
                d=dimensions(turn_angle=angle,mode=mode,width=4,track_spacing=64)
                self.assertEqual((d['corner_radius'],d['edge_radius'],d['key_depth']),(7,1.5,3.5))
                self.assertEqual((d['nut_front'],d['turn_bearing'],d['turn_window']),(15,60,10))
                self.assertEqual((len(d['beam_holes']),len(d['beam_m3'])),(6,4))
                for y,z in d['side_m6']:
                    self.assertEqual((y%15,z%15),(7.5,7.5))
                for y,z in d['side_m3']:
                    self.assertEqual((y%15,z%15),(0,0))
                for x,y in d['beam_holes']:
                    self.assertEqual((x%15,y%15),(0,7.5))
                self.assertEqual(len(d['side_m6']),3 if angle==45 else 11)

    def test_hardware_and_contact_limits(self):
        for angle in (0,30,40,91):
            with self.assertRaises(ValueError):
                dimensions(turn_angle=angle)
        with self.assertRaises(ValueError):
            dimensions(turn_tread=7)
        with self.assertRaises(ValueError):
            dimensions(turn_clearance=-1)
