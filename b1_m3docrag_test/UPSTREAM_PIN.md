# Upstream pin

- Repository: https://github.com/bloomberg/m3docrag
- Local path: `upstream/`
- Commit: `29e6ac2294d6b87075a1d45b8a8df175b214248a`
- Upstream source files modified: **none**

The B1 package imports `ColPaliRetrievalModel` from this pinned checkout and
uses its image/query encoders. Exact closed-document scoring calls the same
ColPali processor's `score_multi_vector`, which implements late-interaction
MaxSim. The MMLongBench adapter, disk cache, evaluation, and hardware-adapted
Qwen2.5 reader live outside `upstream/`.

