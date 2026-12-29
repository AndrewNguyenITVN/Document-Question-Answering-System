from app.query_router import route_query


def test_routes_short_yes_no_as_simple() -> None:
    plan = route_query("Does the model use BERT?", 15, 8)
    assert plan.complexity == "simple"
    assert (plan.candidate_k, plan.final_k) == (12, 6)


def test_routes_multi_evidence_question_as_complex() -> None:
    plan = route_query(
        "Compare both systems and explain why they differ and how each was evaluated across datasets.",
        15,
        8,
    )
    assert plan.complexity == "complex"
    assert plan.intent == "comparison"
    assert (plan.candidate_k, plan.final_k) == (20, 10)


def test_routes_regular_question_without_changing_budget() -> None:
    plan = route_query("What architecture is used for the document encoder in the proposed system?", 15, 8)
    assert plan.complexity == "moderate"
    assert (plan.candidate_k, plan.final_k) == (15, 8)


def test_routes_list_question_to_list_intent() -> None:
    plan = route_query("List the deployment requirements.", 15, 8)
    assert plan.intent == "list"
