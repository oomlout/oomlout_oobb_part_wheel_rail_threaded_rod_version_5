"""Release invariants for the nine-piece wheel rail and the component family."""
import csv
import json
from unittest import TestCase, mock
import xml.etree.ElementTree as ET

import fitz

from part_details import definition_id
from working_oomp_populate import definitions, main
from working_cut import schedule
from working_track import ROOT, design
from working_printed_pieces import describe
from oomp_labels import alpha_codes, digest_for


class RailKitTests(TestCase):
    def test_component_and_kit_definitions(self):
        items = definitions()
        data = json.loads((ROOT/'presentation/project.json').read_bytes())
        ids = [definition_id(record) for record in items]
        self.assertEqual(ids, data['part_ids']+[data['kit_id']])
        self.assertEqual(len(set(ids)),42)
        for item, identity in zip(items,ids):
            self.assertTrue((ROOT/'config/part_details'/identity/'working.yaml').is_file())
            self.assertEqual(item['assembly_required'], identity == data['kit_id'])
            self.assertEqual(item['cut_stock'], identity == data['kit_id'])

    @mock.patch('working_oomp_populate.write_presentation_config')
    @mock.patch('working_oomp_populate.write_extras')
    def test_filtered_population_retains_whole_catalogue(self, write, config):
        selected = main(filter='track_kit')
        write.assert_called_once_with(selected)
        self.assertEqual(len(selected),1)
        self.assertEqual(selected[0]['oobb_type'],'rail_kit')
        self.assertEqual(len(config.call_args.args[0]),42)
        with self.assertRaisesRegex(ValueError,'No rail design'):
            main(filter='unknown_design')

    def test_rods_reach_nuts_and_clear_ends(self):
        folder,kit = design()
        rows = schedule(folder,kit)
        self.assertEqual([r['insertion_mm'] for r in rows],[24,24,22,22])
        with (folder/'cut_list.csv').open(encoding='utf8') as stream:
            saved = list(csv.DictReader(stream))
        for row,record in zip(rows,saved,strict=True):
            self.assertEqual(record,{k:str(v) for k,v in row.items()})
            svg = ET.parse(folder/(row['piece']+'.svg')).getroot()
            self.assertEqual(svg.attrib['width'],str(row['finished_length_mm'])+'mm')
        for length in (380,451):
            kit['stock'][0]['length_mm']=length
            with self.assertRaisesRegex(ValueError,'engagement'):
                schedule(folder,kit)

    def test_independent_piece_exports(self):
        folder,kit = design()
        details=kit['oobb_details']
        rows=describe(folder,details['printed_pieces'])
        self.assertEqual(rows,json.loads((folder/'pieces.json').read_bytes()))
        self.assertEqual(len({r['links']['a'] for r in rows}),9)
        for row,spec in zip(rows,details['printed_pieces'],strict=True):
            piece=folder/row['folder']
            component=folder.parent/details['components'][spec['component']]
            self.assertEqual((piece/'3dpr.stl').read_bytes(),(component/'3dpr.stl').read_bytes())
            self.assertNotRegex((piece/'3dpr.scad').read_text(),r'(?:use|include)\s*<')
            for filename in ('README.md','3dpr.png','piece.yaml'):
                self.assertGreater((piece/filename).stat().st_size,0)

    def test_inventory_matches_guide_and_catalogue(self):
        folder,_=design()
        dest=folder/'assembly'
        book=json.loads((dest/'assembly_manifest.json').read_bytes())
        verified=json.loads((ROOT/'presentation/qa/hardware_sources.json').read_bytes())
        known={item['id']:item['md5_6_alpha'] for item in verified['records']}
        with fitz.open(dest/'assembly_instructions.pdf') as pdf:
            self.assertEqual(len(pdf),12)
            with fitz.open(folder/'cutting.pdf') as cutting:
                self.assertEqual(len(cutting),3)
                for index,sheet in enumerate(cutting):
                    self.assertEqual(sheet.get_text().split('AI-generated')[0],
                                     pdf[index+3].get_text().split('AI-generated')[0])
            for kind,items in book['summary_inventory'].items():
                for item in items:
                    if kind=='hardware':
                        self.assertEqual(known[item['id']],alpha_codes(digest_for(item['id']))[0])
                    for index in (2,6):
                        links={link['uri'] for link in pdf[index].get_links()}
                        self.assertIn(item['identity_source'],links)
                        self.assertIn(item['short_url'],links)
        self.assertEqual(sum(sum(s.values()) for s in book['step_inventory']),21)
        self.assertEqual(sum(item['quantity'] for item in book['summary_inventory']['printed']),9)
