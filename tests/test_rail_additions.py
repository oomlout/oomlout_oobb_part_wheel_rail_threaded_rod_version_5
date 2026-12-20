"""Physical contracts for solid end stops and the separated rows on taller rails."""
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from shapely.geometry import Point,Polygon
import yaml

from working_rail import dimensions,outline
import working_oomp_populate


class RailAdditionsTests(unittest.TestCase):
    def test_taller_profiles_have_upper_longitudinal_bore_and_all_lower_cross_rows(self):
        for mode,depth in (('true',34.5),('3dpr',34.75)):
            for height,rows in ((1,[0]),(3,[-15,0,15]),(5,[-30,-15,0,15,30]),(10,[(i-4.5)*15 for i in range(10)]),(15,[(i-7)*15 for i in range(15)])):
                d=dimensions(mode=mode,height=height,hole_centre_height=22.5,
                    cross_hole_centre_height=7.5,side_hole_layout='all')
                self.assertEqual(d['body_height'],depth)
                self.assertEqual(d['longitudinal_hole_heights'],[22.5])
                self.assertEqual(d['side_hole_rows'],rows)
                self.assertEqual({hole['z'] for hole in d['cross_holes']},{7.5})
                self.assertEqual(d['groove_floor']-22.5-d['hole_diameter_actual']/2,3)

    def test_end_stop_fills_the_running_groove_without_changing_the_envelope(self):
        rail=Polygon(outline())
        stop=Polygon(outline(groove_enabled=False))
        self.assertEqual(rail.bounds,stop.bounds)
        self.assertTrue(stop.contains(Point(0,18)))
        self.assertFalse(rail.contains(Point(0,18)))
        self.assertGreater(stop.area,rail.area)

    def test_populate_covers_all_track_sizes_and_both_paired_stop_gauges(self):
        with TemporaryDirectory() as directory,chdir(directory):
            working_oomp_populate.main()
            ddict_parts=[]
            for path in Path('parts_source').glob('*/working.yaml'):
                ddict_parts.append(yaml.safe_load(path.read_text(encoding='utf-8'))['oobb_details'])
            ddict_taller=[]
            ddict_stops=[]
            for d in ddict_parts:
                if d.get('side_hole_layout')=='all': ddict_taller.append(d)
                if d['oobb_type']=='rail_end': ddict_stops.append(d)
            self.assertEqual(len(ddict_taller),15)
            self.assertEqual(len(ddict_stops),3)
            self.assertEqual({(d['width'],d.get('track_spacing'),d['height']) for d in ddict_taller},
                {(w,g,h) for w,g in ((1,None),(4,60),(4,64)) for h in (1,3,5,10,15)})
            for d in ddict_taller:
                self.assertEqual(d['hole_centre_height'],22.5)
                self.assertEqual(d['cross_hole_centre_height'],7.5)
                self.assertEqual(d['depth'],34.5)
                self.assertEqual(d['key_z_offset'],15)
            for d in ddict_stops:
                self.assertEqual(d['height'],1)
                self.assertFalse(d['groove_enabled'])
                self.assertEqual(d['hole_centre_height'],7.5)


if __name__=='__main__': unittest.main()
