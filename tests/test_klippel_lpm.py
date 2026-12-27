"""Tests for reading Klippel LPM parameter tables.

Run from the repository root:
    python -m unittest tests.test_klippel_lpm
"""

import unittest
import zipfile
from pathlib import Path

from utils.klippel_lpm import parse_lpm

EXAMPLES_ZIP = Path(__file__).parents[1] / "data" / "Attachments-Klippel LPM data examples.zip"
EXAMPLES_DIR = "Attachments-Klippel LPM data examples/"


def read_example(file_name: str) -> str:
    with zipfile.ZipFile(EXAMPLES_ZIP) as zf:
        return zf.read(EXAMPLES_DIR + file_name).decode("utf-8")


class TestExamples(unittest.TestCase):

    def assert_parameters(self, parsed: dict, expected: dict):
        self.assertEqual(set(parsed), set(expected))
        for key, value in expected.items():
            self.assertAlmostEqual(parsed[key], value, places=12, msg=key)

    def test_free_air(self):
        self.assert_parameters(parse_lpm(read_example("new 1 - randomized.txt")),
                               dict(fs=134.2, Qms=10.177, Sd=31.09e-4, Bl=3.337, Re=2.16,
                                    Mms=4.725e-3, Mmd=4.232e-3))

    def test_in_box(self):
        # The driver section comes first; the in-box section repeats Re and Bl and
        # has its own resonance ("f ct") and Q values, which must not be read.
        self.assert_parameters(parse_lpm(read_example("new 4.txt")),
                               dict(fs=234.2, Qms=5.178, Sd=34.21e-4, Bl=2.908, Re=2.58,
                                    Mms=3.863e-3, Mmd=3.637e-3, Vbox=0.150e-3))

    def test_all_examples_parse(self):
        with zipfile.ZipFile(EXAMPLES_ZIP) as zf:
            names = [name for name in zf.namelist() if name.endswith(".txt")]
        self.assertEqual(len(names), 4)
        for name in names:
            parsed = parse_lpm(read_example(name.removeprefix(EXAMPLES_DIR)))
            self.assertLessEqual({"fs", "Qms", "Sd", "Bl", "Re", "Mms", "Mmd"}, set(parsed), name)


class TestVariations(unittest.TestCase):

    def test_free_air_section_wins_regardless_of_order(self):
        text = "*** DRIVER IN BOX ***\nRe\t9.00\tOhm\n\n***** DRIVER *****\nRe\t2.50\tOhm\n"
        self.assertEqual(parse_lpm(text), {"Re": 2.5})

    def test_in_box_only_rows_are_read(self):
        text = "***** DRIVER *****\nRe\t2.50\tOhm\n*** DRIVER IN BOX ***\nVbox\t0.150\tl\n"
        self.assertAlmostEqual(parse_lpm(text)["Vbox"], 0.150e-3)

    def test_decimal_comma_and_crlf(self):
        self.assertEqual(parse_lpm("fs\t134,2\tHz\t\r\nQms\t10,177\t\t\r\n"), {"fs": 134.2, "Qms": 10.177})

    def test_unusable_rows_are_left_out(self):
        text = ("fs\t100\tHz\n"
                "Sd\t31\tmm²\n"  # unknown unit
                "Bl\tn/a\tN/A\n"  # not a number
                "Vbox\t0.000\tl\n")  # not positive
        self.assertEqual(parse_lpm(text), {"fs": 100})

    def test_no_parameters_raises(self):
        for text in ("", "some text\nthat is not\tLPM data"):
            with self.assertRaises(ValueError):
                parse_lpm(text)


if __name__ == "__main__":
    unittest.main()
