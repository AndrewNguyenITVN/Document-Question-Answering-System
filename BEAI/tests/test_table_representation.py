from app.document_processor import DocumentProcessor


def test_table_dual_representation_preserves_cells_and_disambiguates_headers() -> None:
    rows = [
        ["Model", "Score", "Score"],
        ["BERT", "81.2", "79.4"],
        ["BiLSTM", "76.0", "75.1"],
    ]

    markdown = DocumentProcessor._table_to_markdown(rows)
    records = DocumentProcessor._table_to_records(rows)
    embedding_text = DocumentProcessor._table_to_embedding_text(rows)

    assert "| BERT | 81.2 | 79.4 |" in markdown
    assert records[0] == {"Model": "BERT", "Score": "81.2", "Score (2)": "79.4"}
    assert "Row 1: Model = BERT; Score = 81.2; Score (2) = 79.4." in embedding_text


def test_table_records_fill_ragged_rows_without_losing_provenance_position() -> None:
    rows = [["Dataset", "F1"], ["QASPER"]]
    assert DocumentProcessor._table_to_records(rows) == [{"Dataset": "QASPER", "F1": ""}]
