"""Read the parameters of a Klippel LPM (Linear Parameter Measurement) result.

The input is the parameter table as LPM copies it to the clipboard: one
parameter per line, tab-separated as name, value, unit, description. A
measurement in a sealed enclosure has two sections, "***** DRIVER *****" and
"*** DRIVER IN BOX ***", and some rows (Re, Bl, ...) appear in both. The
driver's own values are taken from the section that is not the in-box one.
"""

import re

# Parameter -> (row names, unit -> factor to SI). Row names are compared in
# lower case with spaces removed.
PARAMETERS = {
    "fs": (("fs",), {"hz": 1}),
    "Qms": (("qms",), {"": 1}),
    "Sd": (("sd",), {"cm²": 1e-4, "cm2": 1e-4, "cm^2": 1e-4, "m²": 1, "m2": 1, "m^2": 1}),
    "Bl": (("bl",), {"n/a": 1, "tm": 1, "t·m": 1}),
    "Re": (("re",), {"ohm": 1, "Ω": 1, "ω": 1}),
    "Mms": (("mms",), {"g": 1e-3, "kg": 1}),
    "Mmd": (("mmd", "mmd(sd)"), {"g": 1e-3, "kg": 1}),
    "Vbox": (("vbox",), {"l": 1e-3, "liter": 1e-3, "litre": 1e-3, "m³": 1, "m3": 1, "m^3": 1}),
}

_SECTION_HEADER = re.compile(r"^\*+\s*(.*?)\s*\*+$")


def parse_lpm(text: str) -> dict[str, float]:
    """The parameters found in an LPM parameter table, in SI units.

    Keys are those of PARAMETERS. A row with an unknown unit, a value that is
    not a number or a value that is not positive is left out.
    Raises ValueError when no parameter is found.
    """
    found = {}  # parameter -> (is from the in-box section, value)
    in_box = False

    for line in text.splitlines():
        cells = [cell.strip() for cell in line.split("\t")]
        if header := _SECTION_HEADER.match(cells[0]):
            in_box = "BOX" in header.group(1).upper()
            continue
        if len(cells) < 2:
            continue

        name = cells[0].lower().replace(" ", "")
        unit = cells[2].lower() if len(cells) > 2 else ""
        for parameter, (row_names, unit_factors) in PARAMETERS.items():
            if name not in row_names or unit not in unit_factors:
                continue
            try:
                value = float(cells[1].replace(",", ".")) * unit_factors[unit]
            except ValueError:
                continue
            # a free-air value wins over an in-box one, and the first over a later one
            if value > 0 and (parameter not in found or (found[parameter][0] and not in_box)):
                found[parameter] = (in_box, value)

    if not found:
        raise ValueError("No Klippel LPM parameters found.")
    return {parameter: value for parameter, (_, value) in found.items()}
