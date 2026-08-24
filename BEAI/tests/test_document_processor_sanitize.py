import json
import unittest

from app.document_processor import DocumentProcessor, sanitize_text


class DocumentProcessorSanitizeTest(unittest.TestCase):
    def test_replaces_unpaired_surrogates_before_json_serialization(self):
        sanitized = sanitize_text("alpha\ud800beta\x00\udfff")

        self.assertEqual(sanitized, "alpha\ufffdbeta\ufffd")
        encoded = json.dumps({"content": sanitized}, ensure_ascii=False).encode("utf-8")
        self.assertIn("alpha".encode("utf-8"), encoded)

    def test_section_state_can_continue_across_processing_batches(self):
        state = DocumentProcessor._normalize_section_state({
            "sectionNumber": "3.2",
            "sectionTitle": "Cross-page results",
            "headingPath": ["3 Experiments", "3.2 Cross-page results"],
            "sectionKey": "3-2-cross-page-results",
            "sectionChunkIndex": "4",
        })

        self.assertEqual(state["sectionNumber"], "3.2")
        self.assertEqual(state["headingPath"][-1], "3.2 Cross-page results")
        self.assertEqual(state["sectionChunkIndex"], 4)


if __name__ == "__main__":
    unittest.main()
