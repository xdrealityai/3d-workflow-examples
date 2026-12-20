# SPDX-License-Identifier: Apache-2.0
import io
import json
import struct
import tempfile
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
import zipfile

from scripts.build_examples import fixture
from scripts.build_processing_inputs import build, glb_bytes, three_mf_bytes


class ProcessingInputTests(unittest.TestCase):
    def test_glb_is_indexed_y_up_in_meters(self):
        vertices, faces = fixture("bored-knob", 384)
        data = glb_bytes(vertices, faces)
        magic, version, length = struct.unpack_from("<III", data)
        self.assertEqual((magic, version, length), (0x46546C67, 2, len(data)))
        size, kind = struct.unpack_from("<II", data, 12)
        self.assertEqual(kind, 0x4E4F534A)
        document = json.loads(data[20:20 + size])
        binary_offset = 20 + size + 8
        view = document["bufferViews"][0]
        points = [struct.unpack_from("<3f", data, binary_offset + view["byteOffset"] + i * 12)
                  for i in range(len(vertices))]
        self.assertAlmostEqual(max(p[0] for p in points), .0156, places=8)
        self.assertAlmostEqual(max(p[1] for p in points), .012, places=8)
        indices = document["accessors"][1]
        self.assertEqual(indices["count"], len(faces) * 3)
        index_view = document["bufferViews"][1]
        decoded = struct.unpack_from("<" + "I" * indices["count"], data, binary_offset + index_view["byteOffset"])
        self.assertLess(max(decoded), len(points))
        self.assertEqual(len(set(decoded)), len(points))

    def test_3mf_package_units_axes_and_geometry_only(self):
        vertices, faces = fixture("bored-knob", 384)
        data = three_mf_bytes(vertices, faces)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            self.assertEqual(set(archive.namelist()), {"[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model"})
            root = ET.fromstring(archive.read("3D/3dmodel.model"))
        self.assertEqual(root.attrib["unit"], "millimeter")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
        points = root.findall(".//m:vertex", ns)
        self.assertEqual(len(points), len(vertices))
        self.assertAlmostEqual(max(float(p.attrib["z"]) for p in points), 12)
        self.assertEqual(len(root.findall(".//m:triangle", ns)), len(faces))
        self.assertEqual(len(root.findall("m:build/m:item", ns)), 1)

    def test_higher_resolution_inputs_reproducible_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            a, b = build(root / "a"), build(root / "b")
            self.assertEqual(a, b)
            self.assertEqual([c["inputMetrics"]["triangles"] for c in a["cases"]], [3072, 3072, 6272])
            self.assertEqual(a["cases"][2]["inputMetrics"]["boundaryEdges"], 224)
            for f in a["files"]:
                self.assertEqual((root / "a" / f["path"]).read_bytes(), (root / "b" / f["path"]).read_bytes())
            with self.assertRaises(FileExistsError):
                build(root / "a")


if __name__ == "__main__":
    unittest.main()
