from __future__ import annotations

import hashlib
import json
from typing import Any


FROZEN_SEMANTIC_TAIL = (
    "Answer the question briefly using only the retrieved pages. "
    "If the answer is absent, say Not answerable.\n"
    "Question: {question}"
)

FROZEN_BFULL_PROTOCOL = {
    "role": "user",
    "content_pattern": [
        {
            "repeat_for_each_page": [
                {"type": "text", "text": "Retrieved page rank {rank_1_based}:"},
                {"type": "image"},
            ]
        },
        {"type": "text", "text": FROZEN_SEMANTIC_TAIL},
    ],
}

EXPECTED_BFULL_SEMANTIC_PROTOCOL_SHA256 = (
    "93b16c935f386af4b17f91fa27fcc3eb5dee31057b55baaa35371f5d353176ac"
)

ARM_WRAPPER_SPECS: dict[str, dict[str, Any]] = {
    "A0": {
        "visual": ["Retrieved page rank 1:", "Retrieved page rank 2:", "Retrieved page rank 3:"],
        "text": [],
    },
    "A1": {
        "visual": [],
        "text": ["Text evidence T{rank} | PDF page {display_page} | chunk {chunk_id}"],
        "empty": "[NO_NATIVE_TEXT]",
    },
    "A2": {
        "visual": ["Retrieved page rank 1:", "Retrieved page rank 2:", "Retrieved page rank 3:"],
        "text": ["Same-page text C{rank} | PDF page {display_page} | page_idx {page_idx}"],
        "empty": "[NO_NATIVE_TEXT]",
    },
    "A3": {
        "visual": ["Retrieved page rank 1:", "Retrieved page rank 2:", "Retrieved page rank 3:"],
        "text": ["Text evidence T{rank} | PDF page {display_page} | chunk {chunk_id}"],
        "empty": "[NO_NATIVE_TEXT]",
    },
}


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def text_sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalized_text(value: str) -> str:
    return " ".join(str(value).split())


def normalized_text_sha(value: str) -> str:
    return text_sha(normalized_text(value))


def frozen_protocol_hash() -> str:
    return canonical_sha(FROZEN_BFULL_PROTOCOL)


def semantic_tail_hash() -> str:
    return text_sha(FROZEN_SEMANTIC_TAIL)


def wrapper_hash(arm: str) -> str:
    return canonical_sha(ARM_WRAPPER_SPECS[arm])


def build_messages(
    arm: str,
    question: str,
    images: list[Any],
    evidence: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    if arm not in ARM_WRAPPER_SPECS:
        raise ValueError(f"Unknown arm: {arm}")
    expected_images = 0 if arm == "A1" else 3
    if len(images) != expected_images:
        raise ValueError(f"{arm} requires {expected_images} images, got {len(images)}")
    if arm in {"A1", "A3"} and len(evidence) > 3:
        raise ValueError(f"{arm} cannot contain more than three text chunks")
    if arm == "A2" and len(evidence) != 3:
        raise ValueError("A2 requires exactly three deterministic page-text blocks")

    content: list[dict[str, Any]] = []
    for rank, image in enumerate(images, start=1):
        content.extend(
            [
                {"type": "text", "text": f"Retrieved page rank {rank}:"},
                {"type": "image", "image": image},
            ]
        )
    for rank, item in enumerate(evidence, start=1):
        if arm == "A2":
            label = (
                f"[Same-page text C{rank} | PDF page {item['display_page']} | "
                f"page_idx {item['page_idx']}]"
            )
        else:
            label = (
                f"[Text evidence T{rank} | PDF page {item['display_page']} | "
                f"chunk {item['chunk_id']}]"
            )
        content.append({"type": "text", "text": f"{label}\n{item['text']}"})
    if arm in {"A1", "A3"} and not evidence:
        content.append({"type": "text", "text": "[NO_NATIVE_TEXT]"})
    content.append({"type": "text", "text": FROZEN_SEMANTIC_TAIL.format(question=question)})
    return [{"role": "user", "content": content}]


def symbolic_payload(messages: list[dict[str, Any]]) -> Any:
    result = []
    for message in messages:
        content = []
        for block in message["content"]:
            if block["type"] == "image":
                content.append({"type": "image", "image": "<FROZEN_C3_IMAGE>"})
            else:
                content.append(dict(block))
        result.append({"role": message["role"], "content": content})
    return result


def payload_hash(messages: list[dict[str, Any]]) -> str:
    return canonical_sha(symbolic_payload(messages))


def truncate_prefix(tokenizer: Any, text: str, limit: int) -> tuple[str, int, int]:
    ids = tokenizer.encode(text, add_special_tokens=False)
    original = len(ids)
    if original <= limit:
        return text, original, original
    kept = ids[: max(0, limit)]
    value = tokenizer.decode(kept, skip_special_tokens=True).strip()
    retained = len(tokenizer.encode(value, add_special_tokens=False)) if value else 0
    while retained > limit and kept:
        kept = kept[:-1]
        value = tokenizer.decode(kept, skip_special_tokens=True).strip()
        retained = len(tokenizer.encode(value, add_special_tokens=False)) if value else 0
    return value, original, retained


def pack_a2(
    tokenizer: Any,
    doc_id: str,
    c_pages: list[int],
    page_text: dict[int, str],
) -> list[dict[str, Any]]:
    if len(c_pages) != 3 or len(set(c_pages)) != 3:
        raise ValueError("A2 requires three unique C pages")
    quotas = [342, 341, 341]
    result: list[dict[str, Any]] = []
    for visual_rank, (page_idx, quota) in enumerate(zip(c_pages, quotas), start=1):
        raw = str(page_text.get(page_idx, ""))
        empty = not raw.strip()
        retained, original_tokens, retained_tokens = truncate_prefix(tokenizer, raw.strip(), quota)
        if empty:
            retained = "[NO_NATIVE_TEXT]"
            retained_tokens = 0
        result.append(
            {
                "doc_id": doc_id,
                "visual_rank": visual_rank,
                "page_idx": page_idx,
                "display_page": page_idx + 1,
                "page_text_sha256": text_sha(raw),
                "original_qwen_token_count": original_tokens,
                "retained_qwen_token_count": retained_tokens,
                "quota": quota,
                "empty_text": empty,
                "truncated": original_tokens > retained_tokens and not empty,
                "inside_visual_C3": True,
                "text": retained,
            }
        )
    if sum(item["retained_qwen_token_count"] for item in result) > 1024:
        raise AssertionError("A2 exceeded total token cap")
    return result


def rank_and_pack(
    tokenizer: Any,
    chunks: list[dict[str, Any]],
    scores: list[float],
    visual_pages: list[int],
    max_chunks: int = 3,
    max_qwen_tokens: int = 1024,
) -> dict[str, Any]:
    if len(chunks) != len(scores):
        raise ValueError("chunk/score alignment mismatch")
    ranked = sorted(
        zip(chunks, scores),
        key=lambda item: (
            -float(item[1]),
            int(item[0]["page_idx"]),
            int(item[0]["chunk_idx"]),
            str(item[0]["chunk_id"]),
        ),
    )
    visual_set = set(visual_pages)
    seen_ids: set[str] = set()
    seen_hashes: set[str] = set()
    records: list[dict[str, Any]] = []
    accepted: list[dict[str, Any]] = []
    remaining = max_qwen_tokens

    for bge_rank, (chunk, score) in enumerate(ranked, start=1):
        chunk_id = str(chunk["chunk_id"])
        digest = normalized_text_sha(str(chunk.get("text", "")))
        reason = None
        if chunk_id in seen_ids:
            reason = "DUPLICATE_CHUNK_ID"
        else:
            seen_ids.add(chunk_id)
            if digest in seen_hashes:
                reason = "DUPLICATE_NORMALIZED_TEXT_SHA256"
            else:
                seen_hashes.add(digest)
        record = {
            "doc_id": str(chunk["doc_id"]),
            "page_idx": int(chunk["page_idx"]),
            "display_page": int(chunk["page_idx"]) + 1,
            "chunk_idx": int(chunk["chunk_idx"]),
            "chunk_id": chunk_id,
            "bge_score": float(score),
            "bge_rank": bge_rank,
            "text_sha256": digest,
            "bge_token_count": int(chunk.get("token_count", 0)),
            "original_bge_token_span": [
                int(chunk.get("content_token_start", 0)),
                int(chunk.get("content_token_end", 0)),
            ],
            "inside_visual_C3": int(chunk["page_idx"]) in visual_set,
            "accepted": False,
            "dedup_reason": reason,
        }
        if reason is not None:
            records.append(record)
            continue
        if len(accepted) >= max_chunks:
            record["dedup_reason"] = "CHUNK_COUNT_CAP_REACHED"
            records.append(record)
            continue
        if remaining <= 0:
            record["dedup_reason"] = "TOKEN_CAP_REACHED"
            records.append(record)
            continue
        retained, original_tokens, retained_tokens = truncate_prefix(
            tokenizer, str(chunk.get("text", "")).strip(), remaining
        )
        if retained_tokens <= 0:
            record["dedup_reason"] = "EMPTY_AFTER_TOKENIZATION"
            records.append(record)
            continue
        record.update(
            {
                "accepted": True,
                "dedup_reason": None,
                "original_qwen_token_count": original_tokens,
                "retained_qwen_token_count": retained_tokens,
                "truncated": retained_tokens < original_tokens,
            }
        )
        accepted.append({**record, "text": retained})
        records.append(record)
        remaining -= retained_tokens

    accepted_pages = {item["page_idx"] for item in accepted}
    if not accepted:
        category = "EMPTY_TEXT_CHANNEL"
    elif accepted_pages.issubset(visual_set):
        category = "SAME_PAGE_TEXT_SUPPORT"
    else:
        category = "NEW_PAGE_TEXT_SUPPORT"
    retained_total = sum(item["retained_qwen_token_count"] for item in accepted)
    if len(accepted) > max_chunks or retained_total > max_qwen_tokens:
        raise AssertionError("Text packing budget violation")
    return {
        "accepted": accepted,
        "records": records,
        "accepted_chunks": len(accepted),
        "retained_qwen_content_tokens": retained_total,
        "support_category": category,
    }
