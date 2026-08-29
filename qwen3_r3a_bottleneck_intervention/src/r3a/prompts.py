from __future__ import annotations

from .io_utils import canonical_sha


ARM_A_PROTOCOL = {
    "full_page_label": "Audited gold full page {rank_1_based}:",
    "roi_label": "Automatically selected high-resolution ROI {rank_1_based} from audited page_idx {page_idx}:",
    "instruction": "Answer the question briefly using only the supplied gold pages and automatic ROI crops. If the answer is absent, say Not answerable.\nQuestion: {question}",
    "input_order": "all exact R2 gold full pages in frozen order, then selected ROI crops in deterministic selection order",
}

EVIDENCE_PROTOCOL = {
    "page_label": "Audited gold page_idx {page_idx}:",
    "instruction": (
        "Extract only concise factual evidence from this page that is relevant to the question. "
        "Do not answer the question and do not provide reasoning. Return only valid JSON with this schema: "
        '{"relevant": true_or_false, "evidence": ["short factual item"]}. '
        "Use an empty evidence list when irrelevant.\nQuestion: {question}"
    ),
}

SYNTHESIS_PROTOCOL = {
    "instruction": (
        "Using only the compact evidence records below, answer the question briefly. "
        "Return only the final answer. If the evidence is insufficient, say Not answerable.\n"
        "Question: {question}\nEvidence records:\n{evidence_json}"
    )
}


def protocol_hash(value: dict) -> str:
    return canonical_sha(value)


def arm_a_messages(question: str, full_images: list, roi_images: list, roi_meta: list[dict]) -> list[dict]:
    content: list[dict] = []
    for rank, image in enumerate(full_images, start=1):
        content.extend([{"type": "text", "text": ARM_A_PROTOCOL["full_page_label"].format(rank_1_based=rank)}, {"type": "image", "image": image}])
    for rank, (image, meta) in enumerate(zip(roi_images, roi_meta), start=1):
        content.extend([{"type": "text", "text": ARM_A_PROTOCOL["roi_label"].format(rank_1_based=rank, page_idx=meta["page_idx"])}, {"type": "image", "image": image}])
    content.append({"type": "text", "text": ARM_A_PROTOCOL["instruction"].format(question=question)})
    return [{"role": "user", "content": content}]


def evidence_messages(question: str, page_idx: int, image) -> list[dict]:
    return [{"role": "user", "content": [
        {"type": "text", "text": EVIDENCE_PROTOCOL["page_label"].format(page_idx=page_idx)},
        {"type": "image", "image": image},
        # Replace only the declared question token. str.format would also parse
        # the literal JSON-schema braces in the frozen semantic prompt.
        {"type": "text", "text": EVIDENCE_PROTOCOL["instruction"].replace("{question}", question)},
    ]}]


def synthesis_messages(question: str, evidence_json: str) -> list[dict]:
    return [{"role": "user", "content": SYNTHESIS_PROTOCOL["instruction"].format(question=question, evidence_json=evidence_json)}]
