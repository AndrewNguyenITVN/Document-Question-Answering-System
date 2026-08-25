from __future__ import annotations

import time
from collections import Counter

import numpy as np
import sklearn
from sklearn.tree import DecisionTreeClassifier, export_text

from .config import ACTIONS, BGE_DEPENDENT_FEATURES
from .io_utils import canonical_sha256


def matrix(rows: list[dict], feature_names: list[str]) -> np.ndarray:
    return np.asarray([[float(row["features"][name]) for name in feature_names] for row in rows], dtype=np.float64)


def make_tree(params: dict) -> DecisionTreeClassifier:
    return DecisionTreeClassifier(max_depth=params["max_depth"], min_samples_leaf=params["min_samples_leaf"],
        criterion=params["criterion"], class_weight=params["class_weight"], random_state=params["random_state"])


def export_tree(model: DecisionTreeClassifier, feature_names: list[str]) -> dict:
    tree = model.tree_; classes = [str(x) for x in model.classes_]
    nodes = []
    for i in range(tree.node_count):
        feature_index = int(tree.feature[i])
        counts = [float(x) for x in tree.value[i][0]]
        nodes.append({"node_id": i, "left": int(tree.children_left[i]), "right": int(tree.children_right[i]),
            "feature_index": feature_index, "feature_name": feature_names[feature_index] if feature_index >= 0 else None,
            "threshold": float(tree.threshold[i]), "class_counts": dict(zip(classes, counts)),
            "predicted_action": classes[int(np.argmax(counts))]})
    model_payload = {"format": "safe-json-sklearn-tree-v1", "sklearn_version": sklearn.__version__,
        "feature_names": feature_names, "classes": classes, "nodes": nodes}
    used = sorted({node["feature_name"] for node in nodes if node["feature_name"] is not None})
    lazy = not bool(set(used) & BGE_DEPENDENT_FEATURES)
    return {"model": model_payload, "model_payload_sha256": canonical_sha256(model_payload),
            "human_readable_rules": export_text(model, feature_names=feature_names),
            "used_split_features": used, "lazy_bge_possible": lazy,
            "lazy_bge_definition": "true iff no final-tree split uses a BGE-dependent feature"}


def predict_exported(exported: dict, feature_values: dict) -> str:
    nodes = exported["model"]["nodes"]; node = nodes[0]
    while node["left"] != -1:
        node = nodes[node["left"] if float(feature_values[node["feature_name"]]) <= node["threshold"] else node["right"]]
    return node["predicted_action"]


def train_oof(feature_rows: list[dict], oracle_by_id: dict[str, str], folds: dict, feature_names: list[str], params: dict,
              action_pages_by_id: dict[str, dict[str, list[int]]]) -> tuple[list[dict], dict, dict]:
    by_id = {row["sample_id"]: row for row in feature_rows}; predictions = []; fold_models = []
    inference_ms = []
    for fold in folds["folds"]:
        train_ids, test_ids = fold["train_sample_ids"], fold["test_sample_ids"]
        train_rows, test_rows = [by_id[x] for x in train_ids], [by_id[x] for x in test_ids]
        model = make_tree(params)
        model.fit(matrix(train_rows, feature_names), [oracle_by_id[x] for x in train_ids])
        tick = time.perf_counter(); predicted = model.predict(matrix(test_rows, feature_names)); elapsed = (time.perf_counter() - tick) * 1000
        per_query = elapsed / len(test_ids); inference_ms.extend([per_query] * len(test_ids))
        model_info = export_tree(model, feature_names)
        fold_models.append({"fold": fold["fold"], "train_sample_count": len(train_ids), "test_sample_count": len(test_ids),
                            "train_document_ids": fold["train_document_ids"], "test_document_ids": fold["test_document_ids"],
                            "model_payload_sha256": model_info["model_payload_sha256"],
                            "used_split_features": model_info["used_split_features"], "rules": model_info["human_readable_rules"]})
        for row, action in zip(test_rows, predicted):
            action = str(action); chosen = action_pages_by_id[row["sample_id"]][action]
            predictions.append({"sample_id": row["sample_id"], "doc_id": row["doc_id"], "fold": fold["fold"],
                                "features": row["features"], "predicted_action": action,
                                "action_pages": chosen, "pages_used": len(chosen)})
    order = {row["sample_id"]: i for i, row in enumerate(feature_rows)}
    predictions.sort(key=lambda row: order[row["sample_id"]])
    if len(predictions) != len(feature_rows) or len({x["sample_id"] for x in predictions}) != len(feature_rows):
        raise AssertionError("OOF predictions must cover each sample exactly once")
    telemetry = {"queries": len(predictions), "total_controller_inference_ms": sum(inference_ms),
                 "average_controller_inference_ms_per_query": sum(inference_ms) / len(inference_ms),
                 "max_fold_average_inference_ms_per_query": max(inference_ms)}
    audit = {"fold_models": fold_models, "training_labels_from_train_fold_only": True,
             "test_predictions_created_before_gold_scoring": True}
    return predictions, telemetry, audit


def train_final(feature_rows: list[dict], labels: dict[str, str], feature_names: list[str], params: dict) -> dict:
    model = make_tree(params)
    model.fit(matrix(feature_rows, feature_names), [labels[row["sample_id"]] for row in feature_rows])
    result = export_tree(model, feature_names)
    result.update({"controller": "DecisionTreeClassifier", "parameters": params,
                   "training_population": "exposed validation150 development data",
                   "training_samples": len(feature_rows), "class_distribution": dict(Counter(labels.values())),
                   "in_sample_metrics_used_as_primary": False, "trained_after_oof_completion": True})
    for row in feature_rows:
        sklearn_pred = str(model.predict(matrix([row], feature_names))[0])
        if sklearn_pred != predict_exported(result, row["features"]):
            raise AssertionError("Safe JSON tree inference mismatch")
    return result
