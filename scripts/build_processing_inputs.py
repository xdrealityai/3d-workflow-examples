#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create original, higher-resolution inputs for real browser-tool evaluation."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile

from scripts.build_examples import fixture, metrics, obj_bytes, preview_bytes, stl_bytes


def glb_bytes(vertices, faces):
    # glTF uses meters and Y-up. OBJ/STL fixtures stay in millimeters.
    positions = b"".join(struct.pack("<3f", *(x / 1000 for x in p)) for p in vertices)
    indices = b"".join(struct.pack("<3I", *f) for f in faces)
    binary = positions + indices
    low = [min(p[i] / 1000 for p in vertices) for i in range(3)]
    high = [max(p[i] / 1000 for p in vertices) for i in range(3)]
    document = {
        "asset": {"version": "2.0", "generator": "XDRealityAI Lab original processing fixtures"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1, "material": 0}]}],
        "materials": [{"name": "Neutral geometry", "doubleSided": True,
                       "pbrMetallicRoughness": {"baseColorFactor": [.65, .75, .7, 1], "metallicFactor": 0, "roughnessFactor": .8}}],
        "buffers": [{"byteLength": len(binary)}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": len(positions), "target": 34962},
                        {"buffer": 0, "byteOffset": len(positions), "byteLength": len(indices), "target": 34963}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": len(vertices), "type": "VEC3", "min": low, "max": high},
                      {"bufferView": 1, "componentType": 5125, "count": len(faces) * 3, "type": "SCALAR"}],
    }
    metadata = json.dumps(document, separators=(",", ":")).encode()
    metadata += b" " * (-len(metadata) % 4)
    binary += b"\0" * (-len(binary) % 4)
    size = 12 + 8 + len(metadata) + 8 + len(binary)
    return (struct.pack("<III", 0x46546C67, 2, size)
            + struct.pack("<II", len(metadata), 0x4E4F534A) + metadata
            + struct.pack("<II", len(binary), 0x004E4942) + binary)


def three_mf_bytes(vertices, faces):
    # A geometry-only 3MF package in mm/Z-up. No slicing or printer instructions.
    points = "".join(f'<vertex x="{x:.9g}" y="{-z:.9g}" z="{y:.9g}"/>' for x, y, z in vertices)
    triangles = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in faces)
    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             '<resources><object id="1" type="model"><mesh><vertices>' + points
             + '</vertices><triangles>' + triangles + '</triangles></mesh></object></resources>'
             '<build><item objectid="1"/></build></model>')
    members = {
        "[Content_Types].xml": ('<?xml version="1.0" encoding="UTF-8"?>'
                                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                                '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'),
        "_rels/.rels": ('<?xml version="1.0" encoding="UTF-8"?>'
                         '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                         '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'),
        "3D/3dmodel.model": model,
    }
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, text in members.items():
            item = zipfile.ZipInfo(name, date_time=(2026, 12, 20, 0, 0, 0))
            item.external_attr = 0o100644 << 16
            archive.writestr(item, text.encode())
    return out.getvalue()


def build(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    manifest = {"schemaVersion": 1, "assetLicense": "CC0-1.0", "originalGeometry": True,
                "aiInferencePerformed": False, "physicalPrintingTested": False,
                "GLBUnit": "m", "OBJ_STL_3MFUnit": "mm", "cases": [], "files": []}
    for name in ["fluted-vessel", "bored-knob", "ridge-terrain"]:
        resolution = 56 if name == "ridge-terrain" else 384
        vertices, faces = fixture(name, resolution)
        report = metrics(vertices, faces)
        report["proceduralResolution"] = resolution
        manifest["cases"].append({"id": name, "inputMetrics": report,
                                  "expectedSTEP": "reject_open_boundary" if name == "ridge-terrain" else "export"})
        folder = output / name
        folder.mkdir()
        for suffix, body in [("glb", glb_bytes(vertices, faces)), ("obj", obj_bytes(vertices, faces)),
                             ("stl", stl_bytes(vertices, faces)), ("3mf", three_mf_bytes(vertices, faces)),
                             ("svg", preview_bytes(vertices, faces))]:
            f = folder / ("source." + suffix)
            f.write_bytes(body)
            manifest["files"].append({"path": str(f.relative_to(output)), "bytes": len(body),
                                      "sha256": hashlib.sha256(body).hexdigest()})
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = build(args.output)
    print(json.dumps({"cases": len(result["cases"]), "files": len(result["files"]), "output": str(args.output)}))
