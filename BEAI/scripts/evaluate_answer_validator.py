"""Compare legacy extraction and structured validation on an existing QASPER run."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.answer_validator import validate_answer
from app.mmlongbench import extract_prediction
from app.qasper import qasper_token_f1


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    run = json.loads(args.run.read_text(encoding="utf-8"))
    legacy_scores: list[float] = []
    validated_scores: list[float] = []
    changed = improved = degraded = invalid = 0
    changes: list[dict[str, object]] = []
    by_type: dict[str, dict[str, float]] = {}
    for row in run.get("results") or []:
        generated = str(row.get("generatedAnswer") or "")
        if not generated:
            continue
        answer_format = str(row.get("answerFormat") or "Str")
        legacy = extract_prediction(generated, answer_format)
        validated = validate_answer(generated, str(row.get("question") or ""), answer_format)
        references = row.get("expectedAnswers") or [row.get("expectedAnswer") or ""]
        old_score = max(qasper_token_f1(legacy, value) for value in references)
        new_score = max(qasper_token_f1(validated.answer, value) for value in references)
        legacy_scores.append(old_score)
        validated_scores.append(new_score)
        changed += validated.answer != legacy
        improved += new_score > old_score
        degraded += new_score < old_score
        invalid += not validated.valid
        bucket = by_type.setdefault(validated.answer_type, {"questions": 0, "legacy": 0.0, "validated": 0.0})
        bucket["questions"] += 1
        bucket["legacy"] += old_score
        bucket["validated"] += new_score
        if validated.answer != legacy:
            changes.append({
                "question": row.get("question"),
                "expected": references,
                "legacy": legacy,
                "validated": validated.answer,
                "oldScore": old_score,
                "newScore": new_score,
            })
    for bucket in by_type.values():
        count = bucket["questions"]
        bucket["legacy"] = round(bucket["legacy"] / count, 4)
        bucket["validated"] = round(bucket["validated"] / count, 4)
    print(json.dumps({
        "runId": run.get("id"),
        "questions": len(legacy_scores),
        "legacyF1": round(sum(legacy_scores) / len(legacy_scores), 4),
        "validatedF1": round(sum(validated_scores) / len(validated_scores), 4),
        "delta": round((sum(validated_scores) - sum(legacy_scores)) / len(legacy_scores), 4),
        "changed": changed,
        "improved": improved,
        "degraded": degraded,
        "invalid": invalid,
        "byType": by_type,
        "changes": changes,
    }, indent=2))


if __name__ == "__main__":
    main()
