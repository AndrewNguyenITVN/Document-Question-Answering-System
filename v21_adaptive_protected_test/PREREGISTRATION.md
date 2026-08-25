# V2.1 preregistration

This milestone is retrieval-only development on the already exposed validation-150 population. It is not a final, unseen, or held-out result.

The action space, 12-feature list (conditional on the frozen raw-score audit), oracle utility, 5-fold document-group CV, fixed depth-2 decision tree, statistical seeds, and decision rule are frozen in `preregistered_config.json` before gold-based controller training.

`prepare` may read identifiers, document IDs, page counts, frozen rankings/scores, and the pre-existing text-availability diagnostic. It must not compute or consume gold evidence. It writes the exact feature matrix and document-group folds. Only after these artifacts are committed may `run` create oracle labels and OOF predictions.

Lazy BGE is conservatively declared possible only if the final tree has no split on overlap, BGE-unique, or BGE-score features. No post-hoc pruning or controller repair is allowed.

After V2.1 the workflow stops. V2.2 is recommendation-only.
