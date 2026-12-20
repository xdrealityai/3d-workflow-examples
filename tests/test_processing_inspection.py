# SPDX-License-Identifier: Apache-2.0
import math
from pathlib import Path
import struct
import tempfile
import unittest

from scripts.inspect_processing import inspect, stl_points


class ProcessingInspectionTests(unittest.TestCase):
    def setUp(self):
        self.vertices = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
        self.faces = [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]

    def points(self, faces):
        return [self.vertices[i] for face in faces for i in face]

    def test_closed_open_and_reversed_winding(self):
        self.assertTrue(inspect(self.points(self.faces))[0]["closedEdgeTopology"])
        opened = inspect(self.points(self.faces[:-1]))[0]
        self.assertEqual(opened["boundaryEdges"], 3)
        self.assertFalse(opened["closedEdgeTopology"])
        reversed_face = self.faces[:-1] + [tuple(reversed(self.faces[-1]))]
        self.assertEqual(inspect(self.points(reversed_face))[0]["inconsistentEdges"], 3)

    def test_duplicate_degenerate_nonfinite_and_nonmanifold(self):
        duplicate = inspect(self.points(self.faces + [self.faces[0]]))[0]
        self.assertEqual(duplicate["duplicateFaces"], 1)
        self.assertEqual(duplicate["nonManifoldEdges"], 3)
        self.assertFalse(duplicate["closedEdgeTopology"])
        self.assertEqual(inspect([(0, 0, 0), (1, 0, 0), (2, 0, 0)])[0]["degenerateFaces"], 1)
        with self.assertRaises(AssertionError):
            inspect([(math.nan, 0, 0), (1, 0, 0), (0, 1, 0)])

    def test_binary_stl_reopen_and_truncation(self):
        points = [(1., 2., 3.), (4., 5., 6.), (7., 8., 9.)]
        raw = bytes(80) + struct.pack("<I", 1) + struct.pack("<12fH", 0., 0., 1., *sum((list(p) for p in points), []), 0)
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "test.stl"
            file.write_bytes(raw)
            self.assertEqual(stl_points(file), [list(p) for p in points])
            file.write_bytes(raw[:-1])
            with self.assertRaises(AssertionError):
                stl_points(file)


if __name__ == "__main__":
    unittest.main()
