#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently inspect decoded exports and compare them with actual tool receipts.

GLB triangle data must come from a separately executed Three.js GLTFLoader, not
the tool's processing function. STL and STEP are parsed directly here.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import struct

from scripts.build_examples import preview_bytes


def digest(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()


def inspect(points):
    assert points and len(points) % 3 == 0
    assert all(len(p) == 3 and all(math.isfinite(v) for v in p) for p in points)
    vertices, lookup, faces = [], {}, []
    for start in range(0, len(points), 3):
        face = []
        for point in points[start:start + 3]:
            key = tuple(0.0 if v == 0 else v for v in point)
            if key not in lookup:
                lookup[key] = len(vertices)
                vertices.append(key)
            face.append(lookup[key])
        faces.append(tuple(face))
    edges, directed, unique_faces = Counter(), Counter(), Counter()
    degenerate = 0
    for a, b, c in faces:
        unique_faces[tuple(sorted((a, b, c)))] += 1
        x, y, z = [vertices[i] for i in [a, b, c]]
        u, v = [y[i] - x[i] for i in range(3)], [z[i] - x[i] for i in range(3)]
        area2 = math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        degenerate += area2 == 0
        if area2:
            for first, second in [(a, b), (b, c), (c, a)]:
                edge = tuple(sorted((first, second)))
                edges[edge] += 1
                directed[edge] += 1 if first < second else -1
    low, high = [[operation(v[i] for v in vertices) for i in range(3)] for operation in [min, max]]
    boundary = sum(n == 1 for n in edges.values())
    nonmanifold = sum(n > 2 for n in edges.values())
    inconsistent = sum(n == 2 and directed[e] != 0 for e, n in edges.items())
    duplicate = sum(n - 1 for n in unique_faces.values())
    result = {"triangles": len(faces), "verticesByExactCoordinate": len(vertices),
              "dimensionsMM": [high[i] - low[i] for i in range(3)], "minMM": low, "maxMM": high,
              "boundaryEdges": boundary, "nonManifoldEdges": nonmanifold,
              "inconsistentEdges": inconsistent, "duplicateFaces": duplicate, "degenerateFaces": degenerate,
              "closedEdgeTopology": not any([boundary, nonmanifold, inconsistent, duplicate, degenerate]),
              "method": "Decoded scene triangles; exact-coordinate edge incidence; no self-intersection or wall-thickness test"}
    return result, vertices, faces


def stl_points(file):
    raw = Path(file).read_bytes()
    count = struct.unpack_from("<I", raw, 80)[0]
    assert len(raw) == 84 + count * 50
    return [list(struct.unpack_from("<3f", raw, 84 + n * 50 + 12 + i * 12))
            for n in range(count) for i in range(3)]


def close(actual, expected, tolerance=0.0002):
    assert len(actual) == len(expected)
    assert all(abs(a - b) <= tolerance for a, b in zip(actual, expected)), (actual, expected)


def verify(inputs, exported, decoded, output):
    inputs, exported, decoded, output = map(Path, [inputs, exported, decoded, output])
    run = json.loads((exported / "PROCESSING_RUN.json").read_text())
    source = json.loads((inputs / "manifest.json").read_text())
    assert run["ok"] and len(run["steps"]) == 18
    assert run["inputManifestSHA256"] == digest(inputs / "manifest.json")
    for item in source["files"]:
        file = inputs / item["path"]
        assert digest(file) == item["sha256"] and file.stat().st_size == item["bytes"]
    for step in run["steps"]:
        for item in step["files"]:
            file = exported / item["path"]
            assert digest(file) == item["sha256"] and file.stat().st_size == item["bytes"]
    decoding = json.loads((decoded / "DECODE_VERIFIED.json").read_text())
    assert decoding["ok"] and decoding["noToolProcessingFunctionImported"] and len(decoding["files"]) == 9
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for case in source["cases"]:
        name = case["id"]
        folder = output / name
        folder.mkdir()
        steps = {s["operation"]: s for s in run["steps"] if s["case"] == name}
        record = {"case": name, "inputMetrics": case["inputMetrics"], "files": {}, "operations": {},
                  "aiInferencePerformed": False, "physicalPrintingVerified": False,
                  "visualQualityMetric": "NOT_MEASURED", "selfIntersectionAndWallThickness": "NOT_TESTED"}
        for kind, file in [("source", inputs / name / "source.glb"), ("simplified", exported / name / "simplified.glb"),
                           ("compressed", exported / name / "compressed.glb")]:
            item = next(d for d in decoding["files"] if d["case"] == name and d["kind"] == kind)
            data_file = decoded / item["file"]
            assert digest(data_file) == item["sha256"] and digest(file) == item["sourceSHA256"]
            data = json.loads(data_file.read_text())
            assert data["unit"] == "m" and data["upAxis"] == "Y"
            points = [[x * 1000 for x in p] for p in data["triangles"]]
            measured, vertices, faces = inspect(points)
            assert measured["triangles"] == item["triangles"]
            record["files"][kind] = {"bytes": file.stat().st_size, "sha256": digest(file), **measured}
            image = preview_bytes(vertices, faces).replace(b"Authored fixture", ("Actual " + kind + " mesh").encode())
            (folder / (kind + ".svg")).write_bytes(image)
        close(record["files"]["source"]["dimensionsMM"], case["inputMetrics"]["dimensions"])
        assert record["files"]["source"]["triangles"] == case["inputMetrics"]["triangles"]
        simplified = steps["simplify"]["modelReport"]
        assert record["files"]["simplified"]["triangles"] == simplified["actualTriangles"]
        assert simplified["before"]["triangles"] == record["files"]["source"]["triangles"]
        close(record["files"]["simplified"]["dimensionsMM"], [x * 1000 for x in simplified["after"]["dimensions"]])
        assert record["files"]["compressed"]["triangles"] == record["files"]["source"]["triangles"]
        for op, kind in [("simplify", "simplified"), ("compress", "compressed")]:
            raw = steps[op]["modelReport"]
            assert raw["inputBytes"] == record["files"]["source"]["bytes"]
            assert raw["outputBytes"] == record["files"][kind]["bytes"]
            expected = 100 * (1 - raw["outputBytes"] / raw["inputBytes"])
            assert abs(expected - raw["savedPercent"]) < 1e-8
            record["operations"][op] = {"status": steps[op]["status"], "savedPercent": expected,
                                          "targetReached": raw.get("targetReached"), "actualTriangles": record["files"][kind]["triangles"],
                                          "meshoptQuantization": raw["meshoptQuantization"]}
        for op, filename in [("convert", "converted.stl"), ("print-prep", "print-80mm.stl"), ("3mf-to-stl", "extracted.stl")]:
            file = exported / name / filename
            measured, _, _ = inspect(stl_points(file))
            record["files"][filename] = {"bytes": file.stat().st_size, "sha256": digest(file), "upAxis": "Z", **measured}
            assert file.stat().st_size == steps[op]["modelReport"]["outputBytes"]
            if op == "convert":
                expected = record["files"]["simplified"]
                close(measured["dimensionsMM"], [expected["dimensionsMM"][i] for i in [0, 2, 1]])
                assert measured["triangles"] == expected["triangles"]
            elif op == "print-prep":
                assert abs(max(measured["dimensionsMM"]) - 80) < .0002
                after = steps[op]["modelReport"]["after"]
                for key in ["triangles", "boundaryEdges", "nonManifoldEdges", "inconsistentEdges", "duplicateFaces", "degenerateFaces", "closedEdgeTopology"]:
                    assert measured[key] == after[key], (name, key)
            else:
                assert measured["triangles"] == case["inputMetrics"]["triangles"]
                close(measured["dimensionsMM"], [case["inputMetrics"]["dimensions"][i] for i in [0, 2, 1]])
            record["operations"][op] = {"status": steps[op]["status"], "triangles": measured["triangles"],
                                         "closedEdgeTopology": measured["closedEdgeTopology"], "boundaryEdges": measured["boundaryEdges"]}
        step = steps["glb-to-step"]
        if case["expectedSTEP"] == "reject_open_boundary":
            assert step["status"] == "expected_topology_rejection" and not (exported / name / "faceted.step").exists()
            assert record["files"]["print-80mm.stl"]["boundaryEdges"] > 0
            record["operations"]["glb-to-step"] = {"status": step["status"], "visibleError": step["visibleError"]}
        else:
            file = exported / name / "faceted.step"
            text = file.read_text()
            loops = len(re.findall(r"=\s*POLY_LOOP\s*\(", text))
            assert loops == case["inputMetrics"]["triangles"]
            assert len(re.findall(r"=\s*CLOSED_SHELL\s*\(", text)) == 1
            assert len(re.findall(r"=\s*FACETED_BREP\s*\(", text)) == 1
            assert text.startswith("ISO-10303-21;") and text.rstrip().endswith("END-ISO-10303-21;")
            record["operations"]["glb-to-step"] = {"status": "exported", "planarFaces": loops,
                                                      "structuralChecks": True, "nativeCADValidity": "NOT_CHECKED_IN_THIS_SCRIPT"}
            record["files"]["faceted.step"] = {"bytes": file.stat().st_size, "sha256": digest(file)}
        (folder / "verification.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
        results.append(record)
    result = {"ok": True, "method": "GLTFLoader independent decode plus direct Python STL/STEP parsing; exact-coordinate topology only",
              "exportedFiles": 17, "expectedRejections": 1, "cases": results}
    (output / "INDEPENDENT_VERIFICATION.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ["inputs", "exported", "decoded", "output"]:
        parser.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.inputs, args.exported, args.decoded, args.output)
    print(json.dumps({"ok": result["ok"], "exportedFiles": 17, "expectedRejections": 1}))
