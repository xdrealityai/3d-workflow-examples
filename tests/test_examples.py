# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest

from scripts.build_examples import build, fixture, metrics, stl_bytes


class ExampleTests(unittest.TestCase):
    def test_closed_vessel_and_bored_knob(self):
        for name in ("fluted-vessel", "bored-knob"):
            with self.subTest(name=name):
                vertices, faces = fixture(name, 96)
                report = metrics(vertices, faces)
                self.assertTrue(report["closedEdgeTopology"], report)
                self.assertEqual(report["inconsistentEdges"], 0)
                if name == "bored-knob":
                    # The inner cylindrical wall and bore stay present.
                    self.assertAlmostEqual(min((v[0] ** 2 + v[2] ** 2) ** .5 for v in vertices), 4)

    def test_terrain_is_honestly_open(self):
        report = metrics(*fixture("ridge-terrain", 14))
        self.assertFalse(report["closedEdgeTopology"])
        self.assertEqual(report["boundaryEdges"], 56)
        self.assertEqual(report["triangles"], 392)

    def test_stl_reopen_and_coordinate_conversion(self):
        vertices, faces = fixture("bored-knob", 48)
        data = stl_bytes(vertices, faces)
        count = struct.unpack_from("<I", data, 80)[0]
        self.assertEqual(count, len(faces))
        self.assertEqual(len(data), 84 + 50 * count)
        points = []
        for i in range(count):
            values = struct.unpack_from("<12fH", data, 84 + 50 * i)
            points.extend([values[3:6], values[6:9], values[9:12]])
        self.assertAlmostEqual(min(p[2] for p in points), 0)
        self.assertAlmostEqual(max(p[2] for p in points), 12)
        self.assertAlmostEqual(max(p[0] for p in points), 15.6, places=5)

    def test_reports_detect_duplicate_and_degenerate_faces(self):
        vertices, faces = fixture("fluted-vessel", 48)
        report = metrics(vertices, faces + [faces[0], (0, 0, 0)])
        self.assertEqual(report["duplicateFaces"], 1)
        self.assertEqual(report["degenerateFaces"], 1)
        self.assertFalse(report["closedEdgeTopology"])

    def test_reproducibility_manifest_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = build(root / "first")
            second = build(root / "second")
            self.assertEqual(first, second)
            for item in first["files"]:
                data = (root / "first" / item["path"]).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), item["sha256"])
                self.assertEqual(len(data), item["bytes"])
                self.assertEqual(data, (root / "second" / item["path"]).read_bytes())
            report = json.loads((root / "first" / "bored-knob/report.json").read_text())
            self.assertGreater(report["triangleReduction"], 0)
            self.assertFalse(report["isGeneralMeshSimplifier"])
            with self.assertRaises(FileExistsError):
                build(root / "first")


if __name__ == "__main__":
    unittest.main()
