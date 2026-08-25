from __future__ import annotations

from .config import ACTIONS
from .metrics import values


def utility(selected_pages: list[int], gold_pages: list[int]) -> tuple[float, float, float, int]:
    score = values(selected_pages, gold_pages)
    return score["all_evidence"], score["recall"], score["hit"], -len(selected_pages)


def oracle_action(action_outputs: dict[str, list[int]], gold_pages: list[int]) -> tuple[str, dict]:
    scores = {action: values(action_outputs[action], gold_pages) | {"pages_used": len(action_outputs[action])}
              for action in ACTIONS}
    chosen = max(ACTIONS, key=lambda action: (*utility(action_outputs[action], gold_pages), -ACTIONS.index(action)))
    return chosen, scores
