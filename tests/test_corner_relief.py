"""Cross-path bridge cells retain ribs and turn the last closing direction."""
import math
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
import oobb
import working_scad
from working_corner import dimensions,groove_relief_cells
from working_corner_toolpaths import read_extrusions,root_segments,nozzle_offset

class CornerReliefTests(unittest.TestCase):
    def test_print_only_and_can_be_disabled(self):
        self.assertFalse(dimensions(mode='true')['groove_relief_enabled'])
        self.assertTrue(dimensions(mode='3dpr')['groove_relief_enabled'])
        self.assertFalse(dimensions(mode='3dpr',corner_groove_relief=False)['groove_relief_enabled'])

    def test_openings_turn_the_short_span_between_steps(self):
        d=dimensions(mode='3dpr')
        self.assertLess(d['groove_relief_pitch']-d['groove_relief_land'],d['groove_relief_width'])
        self.assertLess(d['groove_relief_cross_width'],d['groove_relief_cross_length'])
        self.assertAlmostEqual(d['groove_relief_step_height'],.2)
        self.assertAlmostEqual(d['groove_relief_depth'],.4)
        self.assertAlmostEqual(d['groove_relief_min_web'],2.6)

    def test_rib_pitch_and_protected_end_arcs(self):
        d=dimensions(mode='3dpr')
        for radius in (90,150,154):
            cells=groove_relief_cells(d,radius)
            half=(d['groove_relief_pitch']-d['groove_relief_land'])/2
            self.assertGreater(cells[0]['along']-half,30)
            self.assertLess(cells[-1]['along']+half,radius*math.pi/2-30)
            for a,b in zip(cells,cells[1:]): self.assertAlmostEqual(b['along']-a['along'],3)

    def test_builder_emits_nested_cross_slots_only_in_print_mode(self):
        for mode in ('true','3dpr'):
            thing=oobb.get_default_thing(type='corner_version_1')
            with patch.object(oobb,'append_full',wraps=oobb.append_full) as calls:
                working_scad.get_corner_version_1(thing,corner_modes=[mode])
            ddict_steps=[]
            for call in calls.call_args_list:
                if call.kwargs.get('comment','').startswith('cross_path_bridge_step_'):
                    ddict_steps.append(call.kwargs)
            if mode=='true': self.assertEqual(ddict_steps,[])
            else:
                self.assertGreater(len(ddict_steps),100)
                self.assertAlmostEqual(ddict_steps[0]['size'][0],4.8)
                self.assertAlmostEqual(ddict_steps[0]['size'][1],1.8)
                self.assertEqual(ddict_steps[1]['size'][:2],[.8,1.4])

    def test_unsafe_settings_fail_early(self):
        for options in ({'groove_relief_depth':1.1},{'groove_relief_land':3},
            {'groove_relief_width':7},{'groove_relief_end_margin':10},
            {'groove_relief_cross_width':1.5},{'groove_relief_step_height':.4}):
            with self.subTest(options=options),self.assertRaises(ValueError):
                dimensions(mode='3dpr',**options)

    def test_toolpaths_ignore_travel_and_distinguish_crossing_from_following(self):
        gcode='M83\n; Z_HEIGHT: 5.8\nG0 X61.5 Y-61.5\nG1 X64 Y-64 E.1\nG1 X63.5 Y-64.5 E.1\nG0 X20 Y20\n'
        with TemporaryDirectory() as directory:
            path=Path(directory)/'sample.gcode'
            path.write_text(gcode)
            segments=root_segments(read_extrusions(path),np.zeros(3))
        self.assertEqual([s['direction'] for s in segments],['radial','tangent'])

    def test_curved_extrusions_are_not_mistaken_for_straight_cross_bridges(self):
        x=90/math.sqrt(2)
        end=[90*math.cos(-math.pi/4-.02),90*math.sin(-math.pi/4-.02)]
        gcode=f'M83\n; Z_HEIGHT: 5.8\nG0 X{x} Y{-x}\nG2 X{end[0]} Y{end[1]} I{-x} J{x} E.1\n'
        with TemporaryDirectory() as directory:
            path=Path(directory)/'arc.gcode'
            path.write_text(gcode)
            segments=root_segments(read_extrusions(path),np.zeros(3))
        self.assertGreater(len(segments),5)
        self.assertTrue(all(s['direction']=='tangent' for s in segments))

    def test_nozzle_offset_maps_toolpaths_back_to_model_coordinates(self):
        with TemporaryDirectory() as directory:
            path=Path(directory)/'offset.gcode'
            path.write_text('; extruder_offset = 0x2\n',encoding='utf-8')
            np.testing.assert_allclose(nozzle_offset(path),[0,2])
            path.write_text('; no offset\n',encoding='utf-8')
            with self.assertRaises(ValueError): nozzle_offset(path)

    def test_toolpaths_obey_extrusion_and_coordinate_modes(self):
        gcode='M82\nG90\n; Z_HEIGHT: 5.8\nG0 X60 Y-60\nG92 E10\nG1 X61 Y-61 E10.1\nG1 X62 Y-62 E10.1\nG91\nM83\nG1 X1 Y-1 E.1\n'
        with TemporaryDirectory() as directory:
            path=Path(directory)/'modes.gcode'
            path.write_text(gcode,encoding='utf-8')
            segments=read_extrusions(path)
        self.assertEqual(len(segments),2)
        np.testing.assert_allclose(segments[-1]['end'],[63,-63])

if __name__=='__main__': unittest.main()
