"""Check declared example inventories, full taxonomy paths and rebuild stage integration."""
import json
from contextlib import chdir
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import working_action
import working_navigation
import working_oomp_populate


class PresentationTests(unittest.TestCase):
    def test_custom_render_run_lengths_reconcile_scene_and_bom(self):
        part={'oobb_type':'rail_length','taxonomy_1':'oopp','taxonomy_2':'part'}
        with TemporaryDirectory() as directory,chdir(directory):
            working_oomp_populate.write_presentation_config([part],render_approach_sections=7,render_exit_sections=4,render_car_sections=9)
            data=json.loads(Path('presentation/project.json').read_text())
            self.assertEqual(data['printed_parts'][0]['quantity'],11)
            self.assertEqual(data['geometry']['printed_count'],12)
            self.assertEqual(data['scene_parameters']['car_sections'],9)
            self.assertEqual(sum(x['quantity'] for x in data['hardware']),12)
            self.assertEqual(Path('parts_source/catalogue.txt').read_text().strip(),data['part_ids'][0])

    def test_full_taxonomy_keeps_mount_styles_distinct(self):
        common={f'taxonomy_{i}':str(i) for i in range(1,12)}
        plate=working_navigation.leaf_path({**common,'taxonomy_12':'base_plate'})
        tabs=working_navigation.leaf_path({**common,'taxonomy_12':'mounting_tabs'})
        self.assertNotEqual(plate,tabs)
        self.assertEqual(len(plate.parts),13)

    def test_make_all_action_stage_publishes_after_geometry(self):
        calls=[]
        names=('working_publish','working_3mf','working_corner_toolpaths','working_presentation','working_documentation')
        def stage(name): return SimpleNamespace(main=lambda **options:calls.append((name,options)))
        with patch.dict(sys.modules,{name:stage(name) for name in names}):
            working_action.main(filter='test')
        self.assertEqual([name for name,_ in calls],list(names))
        self.assertTrue(all(options['filter']=='test' for _,options in calls))


if __name__=='__main__': unittest.main()
