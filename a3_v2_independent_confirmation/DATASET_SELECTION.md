# Dataset Selection

## Candidates considered

| Candidate | Local | Long/multi-page PDF | Answer labels | Page evidence | Independence | Decision |
|---|---|---|---|---|---|---|
| SciEGQA pinned snapshot | Yes | Yes: 80 PDFs, median 18 pages | Yes | Yes, 1-based pages and boxes | No prior scientific outputs; extended audit passes | Selected |
| MMLongBench-Doc V1 | Yes | Yes | Yes | Partly audited | All 1,091 QA/135 PDFs exposed by BFULL and earlier milestones | Reject |
| MMLongBench-Doc V2 | No usable local snapshot | Unknown locally | Unknown locally | Unknown locally | V1/V2 overlap cannot be established | Reject |
| QASPER | Yes | Scientific PDFs | Yes | Text evidence; local page overlays | Heavily used for application development/evaluation | Reject |
| BEIR SciFact | Yes | No: abstract/passage corpus | Yes | Passage qrels | Wrong document modality and already benchmarked | Reject |
| RGB English | Yes | No: supplied passage contexts | Yes | Dataset-specific | Wrong long-PDF task and already benchmarked | Reject |

## Selection

SciEGQA is selected objectively because it is the only local population satisfying the task shape and minimum size while having no prior model outcomes. It contains 1,623 answerable QA across 80 scientific PDFs with one- or two-page evidence labels. The frozen acquisition audit recorded 80/80 readable PDFs and 1,823 physical pages.

The upstream dataset is publicly downloadable and explicitly intended for research/citation, but its pinned card/repository did not state an explicit license. This remains `LICENSE_NOT_EXPLICITLY_STATED`; public availability is not represented as an explicit redistribution license, and this milestone does not redistribute source PDFs or dataset rows.

The split is deterministic, category-balanced at document level, and outcome-blind: 16 DEV documents/80 QA and 64 TEST documents/320 QA, exactly five hash-selected QA per document.
