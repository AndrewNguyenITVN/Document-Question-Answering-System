from app.answer_validator import is_list_question, is_short_span_question, validate_answer


def test_yes_no_is_constrained_and_citation_removed() -> None:
    result = validate_answer("Yes, it does [paper.pdf, page 2]", "Does the model use BERT?")
    assert result.answer == "Yes"
    assert result.answer_type == "yes_no"


def test_numeric_question_extracts_compact_value() -> None:
    result = validate_answer("The study evaluates 12,500 samples.", "How many samples are evaluated?", "Int")
    assert result.answer == "12,500"
    assert result.answer_type == "numeric"


def test_list_answer_is_not_destructively_rewritten() -> None:
    result = validate_answer("Europarl and MultiUN", "Which datasets were used?")
    assert result.answer == "Europarl and MultiUN"
    assert result.answer_type == "list"


def test_unanswerable_is_normalized() -> None:
    result = validate_answer("The information was not found in the provided documents.", "What is missing?")
    assert result.answer == "Not answerable"
    assert result.answer_type == "unanswerable"


def test_plural_qasper_questions_are_recognized_as_lists() -> None:
    assert is_list_question("What are the baselines?")
    assert is_list_question("What evaluation protocols are provided?")
    assert is_list_question("What are the 18 propaganda techniques?")
    assert is_list_question("Which datasets are used?")
    assert not is_list_question("What is the baseline model?")


def test_singular_entity_questions_are_short_spans() -> None:
    assert is_short_span_question("What is the state-of-the-art model for the task?")
    assert is_short_span_question("What current state of the art method was used for comparison?")
    assert is_short_span_question("What is the baseline model?")
    assert not is_short_span_question("What are the baseline models?")
    assert not is_short_span_question("What is meant by closed test setting?")
