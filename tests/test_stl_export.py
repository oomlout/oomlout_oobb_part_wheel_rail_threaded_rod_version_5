"""Export cleanup preserves real surfaces and exposes structural failures."""
from pathlib import Path
import tempfile
import unittest

import numpy as np
import trimesh

from scad_help import clean_degenerate_stl_faces


class StlExportTests(unittest.TestCase):
    def test_cleanup_does_not_cap_real_holes(self):
        cube=trimesh.creation.box()
        cube.update_faces(np.arange(len(cube.faces))!=0)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'open.stl'
            path.write_text(trimesh.exchange.stl.export_stl_ascii(cube),encoding='ascii')
            self.assertEqual(clean_degenerate_stl_faces(path),0)
            self.assertFalse(trimesh.load_mesh(path).is_watertight)

    def test_collinear_union_edges_remain_closed_after_degenerate_cleanup(self):
        cube=trimesh.creation.box()
        a,b,c=cube.faces[0]
        midpoint=len(cube.vertices)
        vertices=np.vstack([cube.vertices,[(cube.vertices[a]+cube.vertices[b])/2]])
        faces=np.vstack([cube.faces[1:],[[a,midpoint,c],[midpoint,b,c],[a,b,midpoint]]])
        exported=trimesh.Trimesh(vertices,faces,process=False)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'collinear.stl'
            path.write_text(trimesh.exchange.stl.export_stl_ascii(exported),encoding='ascii')
            self.assertEqual(clean_degenerate_stl_faces(path),1)
            result=trimesh.load_mesh(path)
            self.assertTrue(result.is_watertight)
            self.assertTrue(result.is_winding_consistent)
            self.assertEqual(len(result.split()),1)
            self.assertAlmostEqual(result.volume,cube.volume)
            np.testing.assert_allclose(result.bounds,cube.bounds)
            self.assertEqual(clean_degenerate_stl_faces(path),0)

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
