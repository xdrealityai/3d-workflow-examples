# XDRealityAI Lab · 3D workflow examples

Reproducible, original 3D fixtures for exploring mesh processing. Python 3.10+ and its standard library are sufficient. No account, GPU, API key, network call or hosted generation credit is needed to run these examples.

**This repository contains procedural geometry examples, not pretrained AI weights.** Meshes use millimeters. OBJ uses Y-up; the binary STL exports use Z-up. The terrain is an open surface. None of these fixtures has been physically printed by this project.

```sh
python3 scripts/build_examples.py --output out/my-first-run
python3 -m unittest discover -s tests -v
```

The output directory must be new. Each case produces source/coarse OBJ and STL, actual mesh SVG renders, measured JSON and a SHA-256 manifest. The coarse versions resample a known procedural shape; this is **not** an arbitrary mesh simplification algorithm. Triangle counts alone do not measure visual fidelity.

| Case | Try | Preview |
| --- | --- | --- |
| Fluted vessel | Compare silhouette, rim and closed edge topology | [Mesh render](assets/fluted-vessel/source.svg) |
| Bored knob | Inspect a central bore, units and STL coordinate conversion | [Mesh render](assets/bored-knob/source.svg) |
| Ridge terrain | Compare detail and detect the intentional open boundary | [Mesh render](assets/ridge-terrain/source.svg) |

Download the committed [fixtures and reports](assets/manifest.json), or regenerate them. Import an OBJ/STL into your preferred viewer or an XDReality processing tool. The authored cases demonstrate inputs and measurement; they do not imply customer outcomes, AI model quality, parametric CAD reconstruction or printer readiness.

## Free code and paid services

| Item | Boundary |
| --- | --- |
| Code and local example generation in this repo | Apache-2.0. No subscription or per-run charge from this repository. Commercial use is permitted subject to the license. You provide compute. |
| Original generated fixtures and SVG renders under `assets/` | CC0-1.0, as described in [ASSET_LICENSE.md](ASSET_LICENSE.md). No third-party/customer assets included. |
| Existing free XDReality browser tools | Separate hosted product. Their currently documented limits apply; this repository grants no hosted quota or availability guarantee. |
| XDReality cloud generation/API | Separate service using account credits where enabled. Open example code does not provide free cloud generation. Check current availability, prices and balance before submitting a job. |
| Future hosted GPU queues, storage, batch services or support | Proposed service offerings, not features or entitlements delivered by this repository. |
| Future pretrained weights/adapters/datasets | Not included. Each release needs its own provenance, base revision, license and evaluation. |

Released versions of this code and these assets retain their licenses. We may charge for a hosted service without imposing a new subscription requirement on use of an already released copy. XDReality branding is not licensed as a project endorsement.

This is a standalone examples repository. The XDReality website, account system, payment code, provider credentials and private user projects are not distributed here.

## Research and publications

Read the [research roadmap](docs/RESEARCH_ROADMAP.md), [中文方案](docs/OPEN_SOURCE_AND_RESEARCH.zh-CN.md), and [release checklist](docs/RELEASE_CHECKLIST.md).

Current status: examples available; **no trained XDReality model weights, original research paper, accepted publication or benchmark improvement is claimed**. Image-to-mesh and generative Gaussian scenes are planned research tracks. Reproductions, technical reports and original papers will be labeled separately.

Project website: <https://www.xdreality.ai>. Organization: <https://github.com/xdrealityai>. Research artifacts, when actually released, will use <https://huggingface.co/xdrealityai>.
