from __future__ import annotations

from .io_utils import canonical_sha

PROTOCOL = {
    "role": "user",
    "content_pattern": [
        {"repeat_for_each_page": [{"type": "text", "text": "Retrieved page rank {rank_1_based}:"}, {"type": "image"}]},
        {"type": "text", "text": "Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: {question}"},
    ],
}


def prompt_hash() -> str:
    return canonical_sha(PROTOCOL)


def messages(question: str, images: list) -> list[dict]:
    content = []
    for rank, image in enumerate(images, start=1):
        content.extend([
            {"type": "text", "text": f"Retrieved page rank {rank}:"},
            {"type": "image", "image": image},
        ])
    content.append({"type": "text", "text": f"Answer the question briefly using only the retrieved pages. If the answer is absent, say Not answerable.\nQuestion: {question}"})
    return [{"role": "user", "content": content}]

