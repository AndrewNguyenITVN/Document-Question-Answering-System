import unittest

from utils.converter import is_formula_font


class ConverterFontDetectionTest(unittest.TestCase):
    def test_ordinary_italic_prose_is_not_treated_as_formula(self):
        self.assertFalse(is_formula_font("TimesNewRomanPS-ItalicMT"))
        self.assertFalse(is_formula_font("NimbusRoman-Italic"))

    def test_math_symbol_and_code_fonts_remain_protected(self):
        self.assertTrue(is_formula_font("CMMI10"))
        self.assertTrue(is_formula_font("SomeMathFont"))
        self.assertTrue(is_formula_font("CustomSymbol"))
        self.assertTrue(is_formula_font("JetBrainsMono"))


if __name__ == "__main__":
    unittest.main()
