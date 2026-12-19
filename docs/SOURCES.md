# Primary-source review · December 19, 2026

These observations support research planning. They do not state that a complete model stack, dataset or commercial service is cleared for redistribution. No upstream code or weights are bundled.

| Source | Observed scope |
| --- | --- |
| [TRELLIS official repository](https://github.com/microsoft/TRELLIS), [license](https://github.com/microsoft/TRELLIS/blob/main/LICENSE), [dependency notes](https://github.com/microsoft/TRELLIS#%EF%B8%8F-license) | MIT top-level license. README explicitly lists differently licensed submodules. |
| [TRELLIS-image-large official HF metadata](https://huggingface.co/api/models/microsoft/TRELLIS-image-large) | Metadata declares `mit`, ungated, revision `25e0d31ffbebe4b5a97464dd851910efc3002d96`. This was a metadata read, not a weight download or inference test. |
| [TripoSG official repository](https://github.com/VAST-AI-Research/TripoSG), [license](https://github.com/VAST-AI-Research/TripoSG/blob/main/LICENSE) | MIT top-level license. README lists separate model/background-removal dependencies; those require independent review. This open-weight research project is distinct from a hosted Tripo API integration. |
| [TripoSG official HF metadata](https://huggingface.co/api/models/VAST-AI/TripoSG) | Metadata declares `mit`, ungated, revision `2c1c516d22d58db486a058d98d31bb6177344e06`. Metadata only, not a runtime test. |
| [gsplat official license](https://github.com/nerfstudio-project/gsplat/blob/main/LICENSE) | Apache-2.0 renderer/training library. Having this library does not establish a generative model or clear external training data. |
| [Original graphdeco Gaussian Splatting license](https://github.com/graphdeco-inria/gaussian-splatting/blob/main/LICENSE.md) | Explicitly includes noncommercial conditions. Do not silently substitute this implementation into a permissively licensed commercial stack. |
| [OSI Open Source Definition](https://opensource.org/osd) | Use proper open-source terminology; restricted commercial use must be labeled accurately. |
| [HF model cards](https://huggingface.co/docs/hub/model-cards) | Model-card documentation for future actual model releases, including usage, training/evaluation and limitations. |
| [arXiv endorsement](https://info.arxiv.org/help/endorsement.html) | Endorsement is separate from account registration. No paper submission or acceptance is part of this release. |

All listed source and metadata reads returned HTTP 200 on December 19, 2026. Their saved SHA-256 receipts are kept in the maintainer's release evidence. Main-branch links can change; pin exact code, weights and dependency revisions before a real experiment.

This repository's code license text comes from the [Apache Software Foundation](https://www.apache.org/licenses/LICENSE-2.0.txt). The asset dedication text comes from the [SPDX CC0-1.0 license record](https://github.com/spdx/license-list-data/blob/main/text/CC0-1.0.txt).
