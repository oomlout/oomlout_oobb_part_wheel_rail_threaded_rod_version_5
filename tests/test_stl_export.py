"""Export cleanup preserves real surfaces and exposes structural failures."""
from pathlib import Path
import tempfile
import unittest

import numpy as np
import trimesh

from scad_help import clean_degenerate_stl_faces


class StlExportTests(unittest.TestCase):
    def test_zero_area_facets_are_removed_without_changing_the_solid(self):
        cube=trimesh.creation.box()
        vertices=np.vstack([cube.vertices,[[5,5,5],[5+1e-10,5,5],[7,6,5]]])
        faces=np.vstack([cube.faces,[[8,9,10],[8,8,9]]])
        exported=trimesh.Trimesh(vertices,faces,process=False)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"test.stl"
            path.write_bytes(trimesh.exchange.stl.export_stl(exported))
            self.assertEqual(clean_degenerate_stl_faces(path),2)
            result=trimesh.load_mesh(path)
            self.assertTrue(result.is_watertight)
            self.assertEqual(len(result.split()),1)
            self.assertAlmostEqual(result.volume,cube.volume)
            np.testing.assert_allclose(result.bounds,cube.bounds)
            self.assertEqual(clean_degenerate_stl_faces(path),0)
