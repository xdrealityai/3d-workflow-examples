#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the published case bundle, reports, native checks and exact file set."""
import argparse
import hashlib
import json
from pathlib import Path


def check(root):
    root = Path(root).resolve()
    manifest = json.loads((root / "manifest.json").read_text())
    paths = []
    for item in manifest["files"]:
        file = (root / item["path"]).resolve()
        assert file.is_relative_to(root)
        assert file.stat().st_size == item["bytes"], item["path"]
        assert hashlib.sha256(file.read_bytes()).hexdigest() == item["sha256"], item["path"]
        paths.append(item["path"])
    actual = {f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file()}
    assert len(paths) == len(set(paths))
    assert set(paths) | {"manifest.json"} == actual
    run = json.loads((root / "output/PROCESSING_RUN.json").read_text())
    verification = json.loads((root / "verification/INDEPENDENT_VERIFICATION.json").read_text())
    native = json.loads((root / "native-validation.json").read_text())
    assert run["ok"] and len(run["steps"]) == 18
    assert len({(s["case"], s["operation"]) for s in run["steps"]}) == 18
    assert len([s for s in run["steps"] if s["status"] == "exported"]) == 17
    rejected = [s for s in run["steps"] if s["status"] == "expected_topology_rejection"]
    assert len(rejected) == 1 and rejected[0]["case"] == "ridge-terrain"
    assert not (root / "output/ridge-terrain/faceted.step").exists()
    assert verification["ok"] and verification["exportedFiles"] == 17
    for case in verification["cases"]:
        assert case["operations"]["simplify"]["targetReached"]
        for kind in ["source", "simplified", "compressed"]:
            folder = "inputs" if kind == "source" else "output"
            file = root / folder / case["case"] / (kind + ".glb")
            assert hashlib.sha256(file.read_bytes()).hexdigest() == case["files"][kind]["sha256"]
    assert native["ok"] and len(native["checks"]) == 2
    for item in native["checks"]:
        assert item["validShape"] and item["solids"] == 1 and item["faces"] == 3072
        file = root / "output" / item["case"] / "faceted.step"
        assert hashlib.sha256(file.read_bytes()).hexdigest() == item["sha256"]
    return {"ok": True, "files": len(paths), "exports": 17, "expectedRejections": 1}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1] / "assets/processing-2026-12-20")
    args = parser.parse_args()
    print(json.dumps(check(args.root)))
