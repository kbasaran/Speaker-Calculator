# Klippel LPM clipboard import: decisions and open questions

Status on 2026-12-27: implemented (`utils/klippel_lpm.py`, File menu action, `tests/test_klippel_lpm.py`).
Branch: `import-klippel-lpm-data`

Goal: a new module that imports Klippel LPM parameters from the clipboard.

Examples: `data/Attachments-Klippel LPM data examples.zip`. Tab-separated text
(name, value, unit, description), UTF-8, CRLF.
- `new 1/2/3 - randomized.txt`: free air only, no section headers. The values are
  randomized and not self-consistent (in example 2, Mms is lower than Mmd), so they
  can test the parser but not the physics.
- `new 4.txt`: measured in a sealed box. Self-consistent: fs, Qms and Qes recompute
  from Mms, Cms, Rms, Bl and Re within 0.2 %, and Vact = Vas·Vbox/(Vas+Vbox).
  Usable for physics tests.

## Decided
- The Bl input boxes stay at 2 decimals. The import rounds values to fit the boxes.
- The results display of Bl stays at `:.4g`.
- Le is left as it is (LPM gives only Leach `K` and `n`). No approximation from the
  Leach model.
- Xpeak is left as it is.
- No summary dialog and no list of parameters that were not updated: the
  highlighting shows what the import changed.
- No preview before applying.
- If the data has a `Vbox` row, it is imported into the enclosure `Vb` and the
  enclosure type is switched to closed box. Never import `f ct` as fs.
- The import fills the form only. It does not run a model update.
- Changed inputs are highlighted: the value, its tab and the update button turn red
  while the value differs from the one the current model was built with (tab and
  button only for active inputs). Implemented in `InputSectionTabWidget`, so the
  import gets it for free.

## Mapping
| App field | LPM row | Note |
|---|---|---|
| fs, Qms | `fs`, `Qms` | direct, from the free-air section |
| Sd | `Sd` (cm²) | direct |
| Bl, Re | `Bl`, `Re` | rounded to 2 decimals |
| Mms | `Mms` (g) | use motor mode `define_Bl_Re_Mms` |
| Mmd | `Mmd (Sd)` (g) | set on the Bl/Re/Mmd page, which also gets Bl and Re |
| Le | none | left as it is (only Leach `K` and `n` are given) |
| Xpeak | none | left as it is |
| Coil and motor geometry, dead mass | none | coil mode cannot be filled |

## Export format (from `new 4.txt`)
- An in-box export has two sections, `***** DRIVER *****` and
  `*** DRIVER IN BOX ***`. Free-air exports have no section header.
- Re, K, n, Bl, Qtp, n0, Lm and Lnom appear in both sections. The parser must be
  section-aware and take the driver values from the `DRIVER` section.
- The in-box section uses its own labels: `f ct` (with a space), `Mmct`, `Rmct`,
  `Cmct`, `Kmct`, `Qmct`, `Qect`, `Qtct`, `Vact`, `Lambda ct`, `Cmect`, `Lcect`,
  `Rect`. `Qmct` and `Qect` are described as "in free air", but they are in-box values.
- `Vbox` (l, "volume of enclosure"), `Series resistor` and `Sd` are at the end,
  after both sections, together with `rmse Z` and `rmse Hx`.
- In `new 4.txt`, Mmct = Mms and Rmct = Rms, so the free-air values look derived from
  the box measurement with Vbox. Kmct − Kms = 11.04 N/mm against 10.83 N/mm from
  ρc²Sd²/Vbox.
- Units vary: `Lambda s` has unit `N/A` in `new 4.txt` but none in examples 1 to 3.
  `(using laser)` appears in different sections in different files.

## Also decided
- A GUI-free parser module that matches on name, unit and section, not on row position.
  A value from the free-air section wins over an in-box one; rows only in the
  in-box part (Vbox, Sd) are read from there.
- A menu action "Import Klippel LPM from clipboard".
- Feedback: good beep on success. When the clipboard holds no LPM parameters:
  bad beep and a warning box, "No Klippel LPM parameters found in the clipboard."
  / "Copy the parameter table from the LPM results and try again."
- `Series resistor` is ignored, also when it is not 0, and never copied into Rext.
  It is the measurement resistor entered on LPM's Method page, which LPM takes out
  of the measured DC impedance, so the exported Re is the driver's own (Klippel's
  docs: "The measured DC impedance comprises the series resistor and the DC voice
  coil resistance"). No log entries for it or for values clamped by a box.
- Leave excitation and system fields alone.
- LPM equivalents for Qa and Ql were not found; they stay unchanged.

## Implementation notes
- Both motor pages are set: `Bl_p2`, `Re_p2`, `Mmd_p2` (from `Mmd (Sd)`) and
  `Bl_p3`, `Re_p3`, `Mms_p3` (from `Mms`). The pairs sync on `editingFinished`, which
  `setValue` does not trigger, so each box is set directly. Mmd and Mms both come
  from LPM, so their difference is LPM's air mass, not the app's formula.
- Spin boxes round and clamp silently; the highlighted value shows what was set.
- Handled variations: decimal comma, missing rows, unit spellings, section order. The
  micro sign needs no handling: no row with a µ unit is read.

## Open questions
None at the moment.

## References
- https://docs.klippel.de/db-lab/transducer-parameter-identification/lpm/lpm.html
- https://klippel.de/know-how/measurements/transducer-parameters/parameters-of-the-enclosure.html
