import unittest

from utils.converter import (
    Paragraph,
    collision_avoidance_shift,
    detect_page_title_id,
    horizontal_overlap_ratio,
    visual_block_order,
)


class ConverterReflowTest(unittest.TestCase):
    def test_multiline_title_is_detected_separately_from_author_metadata(self):
        title = Paragraph(685, 85, 85, 527, 672, 710, 17.2, True)
        authors = Paragraph(650, 82, 82, 530, 640, 655, 12.0, True)
        affiliation = Paragraph(605, 118, 118, 494, 590, 635, 10.0, True)

        self.assertEqual(
            detect_page_title_id([authors, affiliation, title], 612, 792),
            2,
        )

    def test_visual_order_does_not_depend_on_pdf_stream_order(self):
        lower = Paragraph(400, 70, 70, 290, 395, 410, 10, False)
        upper_right = Paragraph(700, 306, 306, 525, 695, 710, 10, False)
        upper_left = Paragraph(700, 70, 70, 290, 695, 710, 10, False)

        self.assertEqual(
            visual_block_order([lower, upper_right, upper_left]),
            [2, 1, 0],
        )

    def test_overlap_ratio_distinguishes_columns_from_same_flow(self):
        self.assertEqual(horizontal_overlap_ratio(70, 290, 306, 525), 0.0)
        self.assertGreater(horizontal_overlap_ratio(70, 290, 80, 280), 0.9)

    def test_expanded_heading_pushes_the_following_block_down(self):
        shift = collision_avoidance_shift(
            70,
            290,
            baseline_y=690,
            font_size=10,
            source_top_y=680,
            rendered_regions=[(70, 290, 685, 12, 700)],
        )

        self.assertAlmostEqual(shift, 9.0)

    def test_other_column_does_not_push_the_block_down(self):
        shift = collision_avoidance_shift(
            306,
            525,
            baseline_y=690,
            font_size=10,
            source_top_y=680,
            rendered_regions=[(70, 290, 650, 12, 700)],
        )

        self.assertEqual(shift, 0.0)

    def test_tall_margin_region_is_not_mistaken_for_a_block_above(self):
        shift = collision_avoidance_shift(
            70,
            290,
            baseline_y=350,
            font_size=10,
            source_top_y=358,
            rendered_regions=[(12, 300, 23, 9, 249)],
        )

        self.assertEqual(shift, 0.0)


if __name__ == "__main__":
    unittest.main()
