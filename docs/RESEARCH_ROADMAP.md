# Research roadmap · December 19, 2026

This document defines candidate studies. It is not a model release, experimental result or publication. Project labels below are working titles.

## 1. Reproducible workflow examples (available)

Three original procedural fixtures, six mesh variants, actual renders, measurements and file hashes are available. The examples intentionally expose closed versus open edge topology and export coordinates. They are a starting point for engineering validation, not a held-out AI benchmark. Do not tune a model against these examples and then report them as unseen test performance.

December 20 update: the [processing technical report](PROCESSING_REPORT_2026-12-20.md) adds actual simplification, compression, conversion, print preparation, 3MF extraction and faceted STEP outputs for three higher-resolution inputs. All 17 exports were independently decoded or reopened; an open terrain STEP request was rejected. This is an engineering result, separate from the planned AI studies below.

## 2. Image-to-mesh generation (planned)

Question: can an explicitly documented adaptation improve the suitability of generated meshes for a chosen downstream task while preserving geometry and appearance?

- Start with one reproducible baseline, then one controlled adaptation. TRELLIS and TripoSG are candidates, not selected dependencies or endorsed commercial stacks.
- Pin model and code revisions; audit weights, submodules, background-removal models and data separately. A permissive top-level code license does not resolve every dependency or dataset license.
- Use rights-cleared inputs with fixed train/validation/test splits and source-group deduplication. Keep the final test split separate from prompt/hyperparameter iteration.
- Record full-mesh and export success rates, topology findings, geometry metrics when ground truth exists, view consistency, failure cases, runtime and peak memory. Run comparisons under the same hardware and output settings. Report missing metrics explicitly.
- Release an adapter or model checkpoint only after actual training and evaluation. Identify the base model and which parameters changed; do not rename a provider API wrapper as a new model.

Initial deliverable: a pinned inference baseline plus a real results table. Later deliverable: an evaluated adaptation, releaseable checkpoint and model card. A paper requires a meaningful supported contribution; no acceptance or improvement is assumed.

## 3. Gaussian scenes and generation (planned)

First engineering step: reproduce a small, rights-cleared multi-view Gaussian reconstruction and use held-out camera views for evaluation. This is reconstruction, not evidence of single-image/text-to-scene generation.

Research question for the generative track: can a conditional Gaussian-scene method improve consistency in unseen viewpoints while maintaining a bounded storage/rendering budget?

- Begin with a separately audited renderer/training stack; gsplat is a candidate. Its renderer alone is not a generative model.
- Keep reconstruction baselines, pretrained generative priors and XDReality adaptations distinct. Document licenses for each dependency and any training/teacher outputs.
- Fix scene-level splits and camera protocols. Measure PSNR/SSIM/LPIPS where appropriate with identical rendering and ground-truth alignment; report Gaussian count, serialized bytes, render resolution/FPS, training/inference time and peak memory.
- Include challenging viewpoints, missing regions and failure cases. Training-view renders are not held-out quality measurements.
- Publish each actual scene separately from generation weights. PLY/SPZ/GLB scene files are assets, not the general model that generated them.

Potential deliverables: a reconstruction reproduction, a Gaussian compression/quality study, then a genuinely evaluated conditional-generation adaptation if justified. Only the last deliverable may support a claim about a new generative model.

## Publication types

1. **Research notes:** our explanations and limited quotations, with links to original papers; no republication of other authors' PDFs.
2. **Reproduction/technical reports:** exact upstream baseline, protocol, environment, measured results, negative findings and reproducibility instructions.
3. **Original papers/preprints:** a supported contribution with related work, experiments, ablations, limitations and verified authorship. A preprint is labeled a preprint; acceptance is a separate status.

Each public page should state its real status: planned, running, results available, weights available, preprint or accepted. Empty paper listings must not manufacture titles, results, authors or citations. The earlier spatial-relations idea remains a candidate study, not a completed or canceled experiment.

## Upstream review, December 19

The official TRELLIS and TripoSG repositories currently publish MIT top-level licenses; the HF metadata of their named weights must be checked separately. TRELLIS lists differently licensed submodules. TripoSG's default workflow names an RMBG background-removal dependency, which requires a separate review. gsplat publishes Apache-2.0. The original graphdeco Gaussian Splatting implementation publishes a noncommercial license. These are source observations, not clearance for an entire commercial or redistribution stack.

Primary sources and the dates/scope of checks are recorded in [SOURCES.md](SOURCES.md). No weights, training data or GPU job is shipped or executed as part of this examples release.
