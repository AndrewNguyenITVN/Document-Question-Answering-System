from app.llm import select_matched_child_text


def test_long_parent_keeps_dense_matched_child_visible() -> None:
    parent = "prefix " * 200 + "THE MATCHED DEPLOYMENT COMMAND" + " suffix" * 200

    selected = select_matched_child_text(parent, "THE MATCHED DEPLOYMENT COMMAND", 180)

    assert len(selected) <= 180
    assert "THE MATCHED DEPLOYMENT COMMAND" in selected


def test_legacy_context_keeps_prefix_behavior() -> None:
    selected = select_matched_child_text("abcdefghij", "", 5)
    assert selected == "abcde"
