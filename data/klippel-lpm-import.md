# Klippel LPM clipboard import: decisions and open questions

Status on 2026-12-25: evaluation done, no import code written yet.
Branch: `import-klippel-lpm-data`

Goal: a new module that imports Klippel LPM parameters from the clipboard.

Examples: `data/Attachments-Klippel LPM data examples.zip`. Tab-separated text
(name, value, unit, description), UTF-8, CRLF. The values are randomized and not
self-consistent (in example 2, Mms is lower than Mmd), so they can test the parser
but not the physics.

## Decided
- The Bl input boxes stay at 2 decimals. The import rounds values to fit the boxes.
- The results display of Bl stays at `:.4g`.

## Mapping
| App field | LPM row | Note |
|---|---|---|
| fs, Qms | `fs`, `Qms` | direct |
| Sd | `Sd` (cm²) | direct |
| Bl, Re | `Bl`, `Re` | rounded to 2 decimals |
| Mms | `Mms` (g) | use motor mode `define_Bl_Re_Mms` |
| Le | none | only Leach `K` and `n` are given |
| Xpeak | none | not in the LPM data |
| Coil and motor geometry, dead mass | none | coil mode cannot be filled |

## Proposed, not yet confirmed
- A GUI-free parser module that matches on name and unit, not on row position.
- A menu action "Import Klippel LPM from clipboard" with a preview before applying.
- The preview shows the rounded values, the fields left unchanged, and the LPM
  values next to the app-derived Kms, Qes and Qts.
- Approximate Le from the Leach model, Z = K·(jω)^n, as
  Le = K·ω^(n-1)·sin(n·π/2) at 1 kHz, with the frequency editable in the preview.
  The lossy part of the model is dropped.
- Ask for Xpeak in the preview, so the previous driver's value is not kept silently.
- Import Mms rather than Mmd. The app derives Mmd with its own air-load formula,
  so it may differ from the LPM value.
- Warn if `Series resistor` is not 0. Do not guess whether it belongs in Rext.
- Leave excitation and system fields alone.

## Implementation notes
- `Bl_p2`/`Bl_p3`, `Re_p2`/`Re_p3` and `Mmd_p2`/`Mms_p3` are synced on
  `editingFinished`, which `setValue` does not trigger. The import must set both pages.
- Spin boxes round and clamp silently, so compare what was applied with the source.
- Handle variations: micro sign, decimal comma, missing rows, changed labels.

## Enclosure data
- The examples contain no enclosure rows.
- Klippel's documentation indicates LPM covers sealed boxes only: `Vbox` (litre, test
  enclosure volume) and `fct` (resonance in the enclosure). The exact row labels are
  unverified. Vented-box parameters are documented for LSI3, a different module.
- `Vbox` may be only a measurement fixture. If imported, it should be optional and
  off by default. LPM equivalents for Qa and Ql were not found.
- Never import `fct` as fs. It is unverified whether `fs` and the Q values are
  free-air values when the driver was measured in a box.

## Open questions
1. Is Le at 1 kHz, editable in the preview, acceptable?
2. Should the preview ask for Xpeak?
3. Is a self-consistent export available, and one measured in a sealed enclosure?
   Without the latter, list enclosure rows as "not imported" in the first version.
4. Are LPM setups with inductance models other than Leach in use?

## References
- https://docs.klippel.de/db-lab/transducer-parameter-identification/lpm/lpm.html
- https://klippel.de/know-how/measurements/transducer-parameters/parameters-of-the-enclosure.html
