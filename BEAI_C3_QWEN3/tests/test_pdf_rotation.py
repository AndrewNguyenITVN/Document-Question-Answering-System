import unittest

from pdfminer.utils import mult_matrix

from utils.pdfinterp import _inverse_matrix


class PdfRotationMatrixTest(unittest.TestCase):
    def assertIdentity(self, matrix):
        expected = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
        for actual, target in zip(matrix, expected):
            self.assertAlmostEqual(actual, target, places=7)

    def test_inverse_page_matrices_for_all_supported_rotations(self):
        x0, y0, x1, y1 = 11.0, 17.0, 606.0, 859.0
        matrices = [
            (1.0, 0.0, 0.0, 1.0, -x0, -y0),
            (0.0, -1.0, 1.0, 0.0, -y0, x1),
            (-1.0, 0.0, 0.0, -1.0, x1, y1),
            (0.0, 1.0, -1.0, 0.0, y1, -x0),
        ]

        for matrix in matrices:
            with self.subTest(matrix=matrix):
                inverse = _inverse_matrix(matrix)
                self.assertIdentity(mult_matrix(matrix, inverse))
                self.assertIdentity(mult_matrix(inverse, matrix))

    def test_powerpoint_landscape_page_inverse(self):
        matrix = (0.0, -1.0, 1.0, 0.0, 0.0, 595.219970703125)

        self.assertEqual(
            _inverse_matrix(matrix),
            (0.0, 1.0, -1.0, -0.0, 595.219970703125, 0.0),
        )


if __name__ == "__main__":
    unittest.main()
