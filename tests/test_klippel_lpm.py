"""Tests for reading Klippel LPM parameter tables.

Run from the repository root:
    python -m unittest tests.test_klippel_lpm
"""

import unittest

from utils.klippel_lpm import parse_lpm


def lpm_table(*rows: str) -> str:
    "Rows of 'name|value|unit|description' as LPM copies them: tab-separated, CRLF."
    return "".join(row.replace("|", "\t") + "\r\n" for row in rows)


# Tables in the format of an LPM export. All values are invented, not measured:
# do not put measured data here, the repository is public.
_LEACH = ("K|0.0123|Ohm|parameter of Leach's inductance model", "n|0.654||parameter of Leach's inductance model")
_LE_L2_R2 = ("Le|0.250|mH|frequency independent part of voice coil inductance",
             "L2|0.070|mH|para-inductance of voice coil",
             "R2|0.80|Ohm|electrical resistance due to eddy current losses")


def _driver_rows(inductance_rows: tuple) -> tuple:
    return ("Electrical Parameters|||",
            "Re|4.40|Ohm|electrical voice coil resistance at DC",
            *inductance_rows,
            "Cmes|300|µF|electrical capacitance representing moving mass",
            "fs|100.0|Hz|driver resonance frequency ",
            "|||",
            "Mechanical Parameters|||",
            "(using laser)|||",
            "Mms|6.000|g|mechanical mass of driver diaphragm assembly including air load and voice coil",
            "Mmd (Sd)|5.500|g|mechanical mass of voice coil and diaphragm without air load  ",
            "Rms|0.900|kg/s|mechanical resistance of  total-driver losses",
            "Kms|2.40|N/mm|mechanical stiffness of driver suspension",
            "Bl|5.127|N/A|force factor (Bl product)",
            "|||",
            "Loss factors|||",
            "Qtp|0.600||total Q-factor considering all losses",
            "Qms|4.256||mechanical Q-factor of driver in free air considering Rms only",
            "Qes|0.700||electrical Q-factor of driver in free air considering Re only",
            "|||")


# The in-box section repeats Re, Bl and the inductance. They differ here, unlike in
# a real export, to show which section is read.
_IN_BOX_ROWS = ("*** DRIVER IN BOX ***|||",
                "Re|9.90|Ohm|electrical voice coil resistance at DC",
                "Le|0.880|mH|frequency independent part of voice coil inductance",
                "f ct|199.0|Hz|driver resonance frequency in enclosure",
                "Mmct|9.900|g|mechanical mass of driver diaphragm assembly including air load and voice coil",
                "Bl|9.900|N/A|force factor (Bl product)",
                "Qmct|9.900||mechanical Q-factor of driver in free air considering Rmct only",
                "|||")

FREE_AIR_LEACH = lpm_table(*_driver_rows(_LEACH), "Series resistor|0.00|Ohm|resistance of series resistor",
                           "Sd|50.00|cm²|diaphragm area")
FREE_AIR_LE = lpm_table(*_driver_rows(_LE_L2_R2), "Series resistor|0.00|Ohm|resistance of series resistor",
                        "Sd|50.00|cm²|diaphragm area")
IN_BOX_LE = lpm_table("***** DRIVER *****|||", *_driver_rows(_LE_L2_R2), *_IN_BOX_ROWS,
                      "Series resistor|0.00|Ohm|resistance of series resistor",
                      "Vbox|3.000|l|volume of enclosure", "Sd|50.00|cm²|diaphragm area")

DRIVER_VALUES = dict(fs=100, Qms=4.256, Sd=50e-4, Bl=5.127, Re=4.4, Mms=6e-3, Mmd=5.5e-3)


class TestFullTables(unittest.TestCase):

    def assert_parameters(self, parsed: dict, expected: dict):
        self.assertEqual(set(parsed), set(expected))
        for key, value in expected.items():
            self.assertAlmostEqual(parsed[key], value, places=12, msg=key)

    def test_free_air(self):
        "Leach's K and n give no Le."
        self.assert_parameters(parse_lpm(FREE_AIR_LEACH), DRIVER_VALUES)

    def test_with_inductance(self):
        self.assert_parameters(parse_lpm(FREE_AIR_LE), DRIVER_VALUES | dict(Le=0.25e-3))

    def test_in_box(self):
        # The in-box section has its own resonance ("f ct") and Q values, which must not be read.
        self.assert_parameters(parse_lpm(IN_BOX_LE), DRIVER_VALUES | dict(Le=0.25e-3, Vbox=3e-3))


class TestVariations(unittest.TestCase):

    def test_free_air_section_wins_regardless_of_order(self):
        text = "*** DRIVER IN BOX ***\nRe\t9.00\tOhm\n\n***** DRIVER *****\nRe\t2.50\tOhm\n"
        self.assertEqual(parse_lpm(text), {"Re": 2.5})

    def test_in_box_only_rows_are_read(self):
        text = "***** DRIVER *****\nRe\t2.50\tOhm\n*** DRIVER IN BOX ***\nVbox\t3.000\tl\n"
        self.assertAlmostEqual(parse_lpm(text)["Vbox"], 3e-3)

    def test_decimal_comma_and_crlf(self):
        self.assertEqual(parse_lpm("fs\t100,5\tHz\t\r\nQms\t4,256\t\t\r\n"), {"fs": 100.5, "Qms": 4.256})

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
