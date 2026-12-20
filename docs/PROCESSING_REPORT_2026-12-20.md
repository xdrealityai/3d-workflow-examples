# Actual mesh processing on three original fixtures

**Status:** engineering technical report; results available. **Run date:** December 20, 2026. This is a small reproducibility study, with no trained model, paper acceptance or held-out benchmark claim.

## Protocol and artifacts

We generated a fluted vessel, bored knob and intentionally open ridge terrain using this repository. Their higher resolutions produce 3,072, 3,072 and 6,272 triangles. The meshes have no texture images, animation or rigs. They are original procedural assets, not customer uploads or AI-generated examples.

Each input went through the unchanged public [XDReality processing Skill](https://www.xdreality.ai/skills/xdreality-3d-processing.zip), which operates the actual browser tool and downloads its model and report. Runs were sequential in isolated Chrome on Windows. The Skill blocked non-GET/HEAD HTTP requests. It made no paid generation calls or printer commands.

The pinned Skill script SHA-256 is `97951f7d10284f7472d8b63ccc6b0dfeebe5f45c04441ac4e954a688944fc661`; ZIP SHA-256 is `d9203093e944a0b67358c1c4f52e861eb01d4f1b91398dfb62a75f122e2d7467`. The source inputs, outputs, reports and individual hashes are under [assets/processing-2026-12-20](../assets/processing-2026-12-20/manifest.json). Hosted tool implementations may change; a future run is not guaranteed to produce identical bytes. Original inputs regenerate deterministically.

| Operation | Input and settings | Observed outcome |
| --- | --- | --- |
| Simplify | Source GLB; target 1,000 triangles; error 0.01; border unlocked | Three GLBs; all reached 1,000 triangles |
| Compress | Source GLB; default compression | Three GLBs; original triangle counts retained |
| Convert | Simplified GLB → STL; input unit `m` | Three 1,000-triangle STL files, millimeters/Z-up |
| Print preparation | Source STL; `mm`; longest dimension 80 mm | Three STL files; topology findings retained |
| 3MF → STL | Source geometry-only 3MF | Three STL files; source triangle counts retained |
| GLB → STEP | Source GLB; input unit `m` | Two faceted STEP solids; open terrain correctly rejected |

All 18 requests actually ran: **17 exported files and one expected rejection**. This covers these fixtures and settings, rather than every supported input or tool option.

## Measured simplification and compression

| Case | Input triangles | Simplified triangles | Input GLB bytes | Simplified bytes | Saved | Compressed bytes | Saved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Fluted vessel | 3,072 | 1,000 | 56,172 | 5,440 | 90.32% | 11,776 | 79.04% |
| Bored knob | 3,072 | 1,000 | 56,092 | 5,080 | 90.94% | 11,448 | 79.59% |
| Ridge terrain | 6,272 | 1,000 | 115,076 | 5,704 | 95.04% | 18,928 | 83.55% |

Savings are `100 × (1 − outputBytes/inputBytes)`, measured on these GLBs. Compression kept 3,072/3,072/6,272 triangles. Both operations applied Meshopt coordinate quantization, so compression is not lossless geometry storage. For example, the decoded knob height changed from approximately 12.000000 mm to 11.998388 mm. The reports include all measured dimensions; a smaller file is not a measured improvement in fidelity.

![Actual decoded geometry comparison, source / simplified / compressed](../assets/processing-2026-12-20/comparison.png)

The nine individual SVGs under `verification/<case>/` come from independently decoded actual geometry. They use the same orthographic projection and per-image fitting. They show mesh density, rather than an image similarity score or a dimensional overlay. A single projection cannot establish fidelity in all views.

## Independent checks and negative result

The independent decoder uses Three.js `0.180.0` GLTFLoader and meshoptimizer `1.3.0`, without importing the website processor. It reopened nine GLBs: three inputs and six exports. Python then parsed the nine exported binary STL files and the two STEP structures, checked hashes, counts, units, bounds and edge incidence, and compared the results to tool reports. Thus every one of the 17 exported model files was reopened or parsed.

The vessel and knob had zero boundary, nonmanifold, inconsistent, duplicate and degenerate findings under the exact-coordinate edge test before and after simplification. The terrain remained open: 224 source boundary edges, 74 after simplification, and 224 after compression. Fewer open edges after simplification do not mean the surface was repaired. Scaling to 80 mm and 3MF extraction retained its 224 boundary edges.

Terrain STEP export returned: “This mesh has open edges. Close its surface in your editor; this exporter does not fill holes.” No STEP or success report was produced for that request.

A separate native CAD pass used **OCCT through cadquery-ocp `7.9.3.1.1`** on the exact two exported STEP byte streams:

| Case | Native shape validity | Solids | Planar faces | Volume, mm³ |
| --- | --- | ---: | ---: | ---: |
| Fluted vessel | Valid | 1 | 3,072 | 7,447.960449 |
| Bored knob | Valid | 1 | 3,072 | 7,885.317101 |

The native pass also checked dimensions against the tool report within 0.0002 mm and volumes within relative tolerance `1e-5`. These are faceted B-reps, with one plane per triangle, without reconstructed parametric features or design history. The native receipt is separate from the Python inspector, which explicitly does not claim CAD-kernel validation by itself.

The original runner exited nonzero after all 18 jobs because its expected-error assertion omitted the words “open edges.” A Windows ZIP path separator bug also interrupted local extraction. Both were reconciled offline from the original exports, logs and rejection; no tool request was replayed. A later native validation helper initially used the wrong report field; only native file inspection was repeated after correction. The public provenance retains these reporting failures rather than presenting the initial controller as a clean pass.

## Reproduce

Run from the repository root. Output directories must be new. Procedural generation and Python tests require Python 3.10+; decoding requires Node.js 22+ and the pinned npm dependencies. Processing additionally needs the public Skill's Playwright/Chromium runtime.

```sh
python3 -m unittest discover -s tests -v
python3 -m scripts.build_processing_inputs --output out/processing-inputs
npm ci --ignore-scripts

# Set this to an extracted, reviewed copy of the public Skill script.
node scripts/run_processing_cases.mjs --inputs out/processing-inputs \
  --output out/processed --skill /path/to/xdreality-3d-processing/scripts/process.mjs

node scripts/decode_processing.mjs --inputs out/processing-inputs \
  --exported out/processed --output out/decoded
python3 -m scripts.inspect_processing --inputs out/processing-inputs \
  --exported out/processed --decoded out/decoded --output out/verification
```

To inspect the already published outputs without running the browser tools again:

```sh
node scripts/decode_processing.mjs --inputs assets/processing-2026-12-20/inputs \
  --exported assets/processing-2026-12-20/output --output out/published-decoded
python3 -m scripts.inspect_processing --inputs assets/processing-2026-12-20/inputs \
  --exported assets/processing-2026-12-20/output --decoded out/published-decoded \
  --output out/published-verification
python3 scripts/check_processing_assets.py
```

Optional native STEP verification uses a separate Python environment with `pip install -r requirements-native.txt`, then:

```sh
python3 scripts/validate_native_step.py \
  --exported assets/processing-2026-12-20/output --output out/native-validation.json
```

`XDREALITY_DECODER_PACKAGE` may point to an existing package.json with the decoder dependencies; `XDREALITY_OCP_PATH` may point to an existing OCP installation. The public Skill supports its own Playwright and Chrome path variables. Dependencies retain their upstream licenses and are not vendored here.

## Limits and free/paid boundary

We did not measure Hausdorff distance, multi-view silhouette error, texture quality, self-intersections, wall thickness, support requirements, manufacturing tolerances or physical print success. The 80 mm STL is a scaled mesh, not a sliced printer job. The 3MF input has geometry only, without AMS assignments, printer settings or G-code. No Bambu hardware connection was attempted.

Code and documentation use Apache-2.0; original fixture assets, processed copies and reports use CC0-1.0. The optional browser tools are a separate hosted product under their documented limits. The open examples grant no cloud-generation credits, paid storage or hosted GPU quota. No customer result, new AI model, training run or original research contribution is implied.
