from app.llm import OllamaClient, benchmark_answer_instruction


def client() -> OllamaClient:
    value = object.__new__(OllamaClient)
    value.benchmark_short_max_output_tokens = 64
    value.benchmark_max_output_tokens = 192
    value.benchmark_list_max_output_tokens = 384
    return value


def test_output_budget_is_adaptive_to_answer_type() -> None:
    value = client()
    assert value._benchmark_token_limit("Boolean") == 64
    assert value._benchmark_token_limit("Str") == 192
    assert value._benchmark_token_limit("Short") == 64
    assert value._benchmark_token_limit("List") == 384


def test_list_instruction_requires_completeness() -> None:
    instruction = benchmark_answer_instruction("List")
    assert "all requested items" in instruction
