from __future__ import annotations

import json
import os
import time
from hashlib import sha256
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import APIConnectionError, APITimeoutError, InternalServerError, OpenAI, RateLimitError

from .answer_eval import _parse_extraction, score_answer
from .config import DATASET_ROOT, PROJECT_ROOT
from .dataset import MMLongBenchDoc
from .io_utils import read_jsonl, write_jsonl


OFFICIAL_EXTRACTION_PROMPT = PROJECT_ROOT / "eval" / "prompt_for_answer_extraction.md"
DEFAULT_EXTRACTION_MODEL = "gpt-4o-2024-08-06"
RETRYABLE_ERRORS = (APIConnectionError, APITimeoutError, InternalServerError, RateLimitError)


def load_openai_environment() -> Path:
    env_path = PROJECT_ROOT / ".env"
    load_dotenv(env_path, override=False)
    return env_path


class OpenAIAnswerExtractor:
    """Official MMLongBench-Doc GPT-4o answer-extraction protocol."""

    def __init__(
        self,
        model: str | None = None,
        prompt_path: Path = OFFICIAL_EXTRACTION_PROMPT,
        max_attempts: int = 5,
        client: Any | None = None,
    ):
        env_path = load_openai_environment()
        self.model = model or os.getenv("OPENAI_EXTRACTION_MODEL", DEFAULT_EXTRACTION_MODEL)
        self.prompt_path = prompt_path
        self.prompt = prompt_path.read_text(encoding="utf-8")
        self.prompt_sha256 = sha256(self.prompt.encode("utf-8")).hexdigest()
        self.max_attempts = max_attempts
        if client is None:
            if not os.getenv("OPENAI_API_KEY"):
                raise RuntimeError(
                    f"OPENAI_API_KEY is missing. Copy {PROJECT_ROOT / '.env.example'} "
                    f"to {env_path} and place the key there."
                )
            client = OpenAI(max_retries=0, timeout=60.0)
        self.client = client

    def extract(self, question: str, response: str) -> dict[str, Any]:
        started = time.perf_counter()
        last_error: Exception | None = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                completion = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "user", "content": self.prompt},
                        {
                            "role": "assistant",
                            "content": f"\n\nQuestion:{question}\nAnalysis:{response}\n",
                        },
                    ],
                    temperature=0.0,
                    max_tokens=256,
                    top_p=1,
                    frequency_penalty=0,
                    presence_penalty=0,
                )
                raw = (completion.choices[0].message.content or "").strip()
                if not raw:
                    raise ValueError("OpenAI returned an empty extraction response")
                answer, answer_format = _parse_extraction(raw)
                if not answer:
                    raise ValueError(f"Could not parse extracted answer from response: {raw!r}")
                usage = completion.usage.model_dump() if completion.usage is not None else None
                return {
                    "api_extracted_answer": answer,
                    "api_extracted_format": answer_format,
                    "api_extraction_raw": raw,
                    "api_extraction_model": completion.model or self.model,
                    "api_extraction_requested_model": self.model,
                    "api_extraction_request_id": completion.id,
                    "api_extraction_usage": usage,
                    "api_extraction_attempts": attempt,
                    "api_extraction_ms": round((time.perf_counter() - started) * 1000, 2),
                    "api_extraction_prompt_sha256": self.prompt_sha256,
                    "api_extraction_config": {
                        "temperature": 0.0,
                        "max_tokens": 256,
                        "top_p": 1,
                        "frequency_penalty": 0,
                        "presence_penalty": 0,
                    },
                    "api_extraction_error": None,
                }
            except RETRYABLE_ERRORS as error:
                last_error = error
                if attempt == self.max_attempts:
                    break
                time.sleep(min(2 ** (attempt - 1), 8))
            except Exception:
                raise
        assert last_error is not None
        raise RuntimeError(f"OpenAI extraction failed after {self.max_attempts} attempts: {last_error}") from last_error


def run_openai_extraction(
    input_path: Path,
    output_path: Path,
    model: str | None,
    prompt_path: Path,
    max_attempts: int = 5,
    limit: int | None = None,
    force: bool = False,
) -> None:
    rows = read_jsonl(input_path)
    if limit is not None:
        rows = rows[:limit]
    completed_by_id: dict[str, dict] = {}
    if output_path.exists() and not force:
        completed_by_id = {row["sample_id"]: row for row in read_jsonl(output_path)}
    extractor = OpenAIAnswerExtractor(model, prompt_path, max_attempts)
    # Older B1 retrieval/generation JSONL files predate the answer-format field.
    # Enrich only the newly written extraction artifact from the official metadata;
    # never modify the input artifact.
    answer_formats = {
        sample.sample_id: sample.answer_format
        for sample in MMLongBenchDoc(DATASET_ROOT).samples
    }

    def attach_score(row: dict) -> dict:
        answer_format = row.get("answer_format") or answer_formats.get(row.get("sample_id"))
        if answer_format:
            row["answer_format"] = answer_format
        if row.get("api_extracted_answer") and row.get("gold_answer") is not None and answer_format:
            row["api_extracted_score"] = score_answer(
                row["gold_answer"], row["api_extracted_answer"], answer_format
            )
        return row

    failures: list[str] = []
    for row in rows:
        sample_id = row["sample_id"]
        existing = completed_by_id.get(sample_id)
        is_exact_resume = (
            existing
            and existing.get("api_extracted_answer")
            and not existing.get("api_extraction_error")
            and existing.get("api_extraction_requested_model") == extractor.model
            and existing.get("api_extraction_prompt_sha256") == extractor.prompt_sha256
        )
        if is_exact_resume:
            completed_by_id[sample_id] = attach_score(existing)
            print(json.dumps({"sample_id": sample_id, "status": "resumed"}, ensure_ascii=False))
            continue
        enriched = dict(row)
        try:
            enriched.update(extractor.extract(row["question"], row.get("prediction", "")))
            attach_score(enriched)
            status = "completed"
        except Exception as error:
            enriched.update({
                "api_extracted_answer": "",
                "api_extracted_format": "",
                "api_extraction_model": extractor.model,
                "api_extraction_requested_model": extractor.model,
                "api_extraction_error": f"{type(error).__name__}: {error}",
            })
            failures.append(sample_id)
            status = "failed"
        completed_by_id[sample_id] = enriched
        ordered = [completed_by_id[item["sample_id"]] for item in rows if item["sample_id"] in completed_by_id]
        write_jsonl(output_path, ordered)
        print(json.dumps({"sample_id": sample_id, "status": status, "api_extracted_answer": enriched.get("api_extracted_answer", "")}, ensure_ascii=False))
    ordered = [completed_by_id[item["sample_id"]] for item in rows if item["sample_id"] in completed_by_id]
    write_jsonl(output_path, ordered)
    if failures:
        raise RuntimeError(f"OpenAI extraction failed for {len(failures)} samples: {failures}")
