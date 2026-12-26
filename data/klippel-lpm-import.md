# Klippel LPM clipboard import: decisions and open questions

Status on 2026-12-26: evaluation done, no import code written yet.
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
- Le is set to 0 when the import has no Le value. LPM gives only Leach `K` and `n`,
  so in practice Le becomes 0. No approximation from the Leach model.
- Xpeak is left as it is.
- After the import the user gets a list of the parameters that were imported and
  the parameters that were not updated.
- If the data has a `Vbox` row, it is imported into the enclosure `Vb` and the
  enclosure type is switched to closed box. Never import `f ct` as fs.
- The import fills the form only. It does not run a model update.
- Changed inputs are highlighted: the label and the tab name turn orange while the
  value differs from the one the current model was built with. Implemented in
  `InputSectionTabWidget.remember_built_values()`, so the import gets it for free.

## Mapping
| App field | LPM row | Note |
|---|---|---|
| fs, Qms | `fs`, `Qms` | direct, from the free-air section |
| Sd | `Sd` (cm²) | direct |
| Bl, Re | `Bl`, `Re` | rounded to 2 decimals |
| Mms | `Mms` (g) | use motor mode `define_Bl_Re_Mms` |
| Le | none | set to 0 (only Leach `K` and `n` are given) |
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

## Proposed, not yet confirmed
- A GUI-free parser module that matches on name, unit and section, not on row position.
- A menu action "Import Klippel LPM from clipboard" with a preview before applying.
- The preview shows the rounded values, the fields left unchanged, and the LPM
  values next to the app-derived Kms, Qes and Qts.
- Import Mms rather than Mmd. The app derives Mmd with its own air-load formula,
  so it may differ from the LPM value.
- Warn if `Series resistor` is not 0. Do not guess whether it belongs in Rext.
- Leave excitation and system fields alone.
- LPM equivalents for Qa and Ql were not found; they stay unchanged.

## Implementation notes
- `Bl_p2`/`Bl_p3`, `Re_p2`/`Re_p3` and `Mmd_p2`/`Mms_p3` are synced on
  `editingFinished`, which `setValue` does not trigger. The import must set both pages.
- Spin boxes round and clamp silently, so compare what was applied with the source.
- Handle variations: micro sign, decimal comma, missing rows, changed labels.

## Open questions
None at the moment.

## References
- https://docs.klippel.de/db-lab/transducer-parameter-identification/lpm/lpm.html
- https://klippel.de/know-how/measurements/transducer-parameters/parameters-of-the-enclosure.html
