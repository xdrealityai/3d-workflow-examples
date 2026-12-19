#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build authored mesh fixtures and measured reports. No AI or network calls."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import struct


def revolve(profile, segments, closed=False):
    vertices, rings, faces = [], [], []
    for radius, height, amplitude, lobes in profile:
        ring = []
        for i in range(1 if radius == 0 else segments):
            angle = 2 * math.pi * i / segments
            r = radius + amplitude * math.cos(lobes * angle)
            ring.append(len(vertices))
            vertices.append((r * math.cos(angle), height, r * math.sin(angle)))
        rings.append(ring)
    pairs = list(zip(rings, rings[1:]))
    if closed:
        pairs.append((rings[-1], rings[0]))
    for lower, upper in pairs:
        for i in range(segments):
            j = (i + 1) % segments
            if len(lower) == 1:
                faces.append((lower[0], upper[i], upper[j]))
            elif len(upper) == 1:
                faces.append((lower[i], upper[0], lower[j]))
            else:
                faces.extend(((lower[i], upper[i], upper[j]),
                              (lower[i], upper[j], lower[j])))
    return vertices, faces


def fixture(kind, resolution):
    if kind == "fluted-vessel":
        profile = [(0, 0, 0, 0), (16, 0, .45, 12), (18, 30, .45, 12),
                   (16, 30, .45, 12), (14, 2, .45, 12), (0, 2, 0, 0)]
        return revolve(profile, resolution)
    if kind == "bored-knob":
        profile = [(4, 0, 0, 0), (15, 0, .6, 16),
                   (15, 12, .6, 16), (4, 12, 0, 0)]
        return revolve(profile, resolution, closed=True)
    if kind != "ridge-terrain":
        raise ValueError("unknown fixture")
    n = resolution
    vertices, faces = [], []
    for z in range(n + 1):
        for x in range(n + 1):
            u, v = x / n, z / n
            h = 2 + 15 * math.exp(-((u - .5) ** 2 + (v - .5) ** 2) * 12)
            h += 2 * math.sin(u * 18) * math.cos(v * 12)
            vertices.append((60 * (u - .5), h, 60 * (v - .5)))
    for z in range(n):
        for x in range(n):
            a = z * (n + 1) + x
            b, c, d = a + 1, a + n + 1, a + n + 2
            faces.extend(((a, c, b), (b, c, d)))
    return vertices, faces


def metrics(vertices, faces):
    edges, directions, seen = Counter(), Counter(), set()
    duplicate = degenerate = 0
    for face in faces:
        key = tuple(sorted(face))
        duplicate += key in seen
        seen.add(key)
        a, b, c = [vertices[i] for i in face]
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
                 u[0] * v[1] - u[1] * v[0])
        degenerate += math.hypot(*cross) < 1e-10
        for i in range(3):
            a, b = face[i], face[(i + 1) % 3]
            key = tuple(sorted((a, b)))
            edges[key] += 1
            directions[key] += 1 if a < b else -1
    low = [min(v[i] for v in vertices) for i in range(3)]
    high = [max(v[i] for v in vertices) for i in range(3)]
    boundary = sum(count == 1 for count in edges.values())
    nonmanifold = sum(count > 2 for count in edges.values())
    inconsistent = sum(count == 2 and directions[key] != 0 for key, count in edges.items())
    return {"vertices": len(vertices), "triangles": len(faces), "unit": "mm", "upAxis": "Y",
            "dimensions": [round(high[i] - low[i], 6) for i in range(3)],
            "boundaryEdges": boundary, "nonManifoldEdges": nonmanifold,
            "inconsistentEdges": inconsistent, "duplicateFaces": duplicate,
            "degenerateFaces": degenerate,
            "closedEdgeTopology": not any((boundary, nonmanifold, inconsistent, duplicate, degenerate)),
            "limitations": ["Index-based edge checks; not a self-intersection or wall-thickness test.",
                            "A successful export does not establish physical printability."]}


def obj_bytes(vertices, faces):
    lines = ["# XDRealityAI Lab authored fixture; CC0-1.0; millimeters; Y-up"]
    lines.extend("v " + " ".join(format(x, ".9g") for x in v) for v in vertices)
    lines.extend("f " + " ".join(str(x + 1) for x in f) for f in faces)
    return ("\n".join(lines) + "\n").encode()


def stl_bytes(vertices, faces):
    # STL has no unit metadata. Convert Y-up to Z-up while preserving orientation.
    out = bytearray(b"XDRealityAI Lab CC0-1.0; mm; Z-up; not physically tested".ljust(80, b" "))
    out.extend(struct.pack("<I", len(faces)))
    for face in faces:
        points = [(vertices[i][0], -vertices[i][2], vertices[i][1]) for i in face]
        a, b, c = points
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        normal = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        length = math.hypot(*normal) or 1
        values = [x / length for x in normal] + [x for point in points for x in point]
        out.extend(struct.pack("<12fH", *values, 0))
    return bytes(out)


def preview_bytes(vertices, faces):
    # Direct orthographic render of the actual mesh; no generative image service.
    projected = [(x * .78 - z * .62, y * -.90 + (x + z) * .28) for x, y, z in vertices]
    low = [min(v[i] for v in projected) for i in range(2)]
    high = [max(v[i] for v in projected) for i in range(2)]
    scale = min(600 / max(high[0] - low[0], 1), 360 / max(high[1] - low[1], 1))
    cx, cy = [(low[i] + high[i]) / 2 for i in range(2)]
    points = [(360 + (x - cx) * scale, 210 + (y - cy) * scale) for x, y in projected]
    ordered = sorted(faces, key=lambda face: sum(vertices[i][0] + vertices[i][2] for i in face))
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="460" viewBox="0 0 720 460" role="img" aria-label="Orthographic render of an authored procedural mesh">',
             '<rect width="720" height="460" fill="#10131e"/>']
    for face in ordered:
        coords = " ".join(f"{points[i][0]:.2f},{points[i][1]:.2f}" for i in face)
        parts.append(f'<polygon points="{coords}" fill="#7596ba" stroke="#25364b" stroke-width=".45"/>')
    parts.append('<text x="24" y="438" fill="#d5e0ee" font-family="sans-serif" font-size="15">Authored fixture · actual mesh render · no AI inference</text></svg>')
    return "\n".join(parts).encode()


def build(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    manifest = {"schemaVersion": 1, "generator": "scripts/build_examples.py",
                "origin": "Original procedural geometry, not an AI model or customer work.",
                "assetLicense": "CC0-1.0", "aiInferencePerformed": False,
                "physicalPrintingTested": False, "files": [], "cases": []}
    for kind in ("fluted-vessel", "bored-knob", "ridge-terrain"):
        resolutions = (96, 48) if kind != "ridge-terrain" else (28, 14)
        reports = {}
        for label, resolution in zip(("source", "coarse"), resolutions):
            vertices, faces = fixture(kind, resolution)
            report = metrics(vertices, faces)
            report["proceduralResolution"] = resolution
            reports[label] = report
            for suffix, data in (("obj", obj_bytes(vertices, faces)),
                                 ("stl", stl_bytes(vertices, faces)),
                                 ("svg", preview_bytes(vertices, faces))):
                name = f"{kind}/{label}.{suffix}"
                path = output / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(data)
                manifest["files"].append({"path": name, "bytes": len(data),
                                           "sha256": hashlib.sha256(data).hexdigest()})
        reports.update({"case": kind, "method": "Re-evaluate the known procedural shape at fewer samples.",
                        "isGeneralMeshSimplifier": False, "unit": "mm",
                        "triangleReduction": round(1 - reports["coarse"]["triangles"] / reports["source"]["triangles"], 6)})
        data = (json.dumps(reports, indent=2, sort_keys=True) + "\n").encode()
        name = f"{kind}/report.json"
        (output / name).write_bytes(data)
        manifest["files"].append({"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        manifest["cases"].append({"id": kind, "report": name})
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New directory; existing data is never overwritten.")
    args = parser.parse_args()
    manifest = build(args.output)
    print(json.dumps({"cases": len(manifest["cases"]), "files": len(manifest["files"]), "output": str(args.output)}))
