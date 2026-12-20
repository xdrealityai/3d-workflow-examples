#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen the two actual STEP exports with OCCT and check the tool reports."""
import argparse
import datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys


def validate(exported, output):
    if os.environ.get("XDREALITY_OCP_PATH"):
        sys.path.insert(0, os.environ["XDREALITY_OCP_PATH"])
    version = importlib.metadata.version("cadquery-ocp")
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE

    checks = []
    for name in ["fluted-vessel", "bored-knob"]:
        file = Path(exported) / name / "faceted.step"
        report = json.loads(file.with_name(file.name + ".report.json").read_text())
        reader = STEPControl_Reader()
        assert reader.ReadFile(str(file)) == IFSelect_RetDone
        assert reader.TransferRoots() > 0
        shape = reader.OneShape()
        assert not shape.IsNull() and BRepCheck_Analyzer(shape).IsValid(), name

        def count(kind):
            explorer, number = TopExp_Explorer(shape, kind), 0
            while explorer.More():
                number += 1
                explorer.Next()
            return number

        assert count(TopAbs_SOLID) == 1
        assert count(TopAbs_FACE) == report["step"]["triangles"]
        box = Bnd_Box()
        BRepBndLib.Add_s(shape, box)
        bounds = box.Get()
        dimensions = [bounds[i + 3] - bounds[i] for i in range(3)]
        assert all(abs(a - b) < .0002 for a, b in zip(dimensions, report["after"]["dimensions"]))
        properties = GProp_GProps()
        BRepGProp.VolumeProperties_s(shape, properties)
        volume = properties.Mass()
        assert abs(volume - report["step"]["volumeMM3"]) < abs(volume) * 1e-5
        checks.append({"case": name, "file": name + "/faceted.step",
                       "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
                       "validShape": True, "solids": 1, "faces": count(TopAbs_FACE),
                       "dimensionsMM": dimensions, "volumeMM3": volume})
    result = {"ok": True, "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "nativeCADKernel": "OCCT via cadquery-ocp" + version,
              "checks": checks, "physicalPrinting": False}
    with Path(output).open("x") as target:
        json.dump(result, target, indent=2)
        target.write("\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exported", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = validate(args.exported, args.output)
    print(json.dumps({"ok": True, "nativeValidSolids": len(result["checks"])}))
