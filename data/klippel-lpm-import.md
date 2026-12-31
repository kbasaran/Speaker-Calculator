# Klippel LPM clipboard import: decisions and status

Status on 2026-12-29: implemented and committed. Tested with a table copied directly
from LPM (Leach inductance model); the menu action and highlighting work too.
Le import added on 2026-12-31.
Branch: `import-klippel-lpm-data`

Goal: import Klippel LPM parameters from the clipboard into the input form.

## Changes on this branch
- Change highlighting for all inputs (`gui/input_section_tab_widget.py`, wired up in
  `gui/main_window.py`), see below.
- Version 0.9.0 (`config/app_config.py`). The save format is unchanged, so no
  conversion step was added to `utils/version_convert.py`.
- The LPM import: parser `utils/klippel_lpm.py`, File menu action
  "Import Klippel LPM from clipboard" (`MainWindow.import_klippel_lpm_from_clipboard`),
  `InputSectionTabWidget.set_values()`, tests `tests/test_klippel_lpm.py`.

## Change highlighting
- An input whose value differs from the one the current model was built with is
  shown in red (`HIGHLIGHT_COLOR`, `#e5484d`, readable on light and dark themes):
  the value text of spin boxes, text boxes and combo boxes, and the checked radio
  button of a choice. Set through the widget palette, so own style sheets are kept
  and disabled widgets stay grey.
- The tab name and the "Update results" button turn red too, but only for changed
  inputs that take part in the model (`input_is_active`: enabled and not on a hidden
  stacked page). The report uses the same check to choose which inputs it lists.
- `remember_built_values()` is called after each successful model build. It stores
  the values and clears all highlights. Values are compared as `json.dumps` output,
  so the NaN from empty wire table cells counts as equal to itself.
- Tab and button colours are refreshed by a zero-delay timer, after a change has
  disabled or hidden other inputs.

## Import behaviour
- Fills the form only. No model update, no preview, no summary dialog, no list of
  parameters that were not updated: the highlighting shows what changed.
- Success: good beep. No LPM parameters in the clipboard (empty, not text, or none
  of the rows below): bad beep and a warning box titled "Klippel LPM import",
  "No Klippel LPM parameters found in the clipboard." / "Copy the parameter table
  from the LPM results and try again." The form is not touched.
- The clipboard is read through Qt, not pyperclip.
- No log entries.

| App field | LPM row | Note |
|---|---|---|
| fs, Qms | `fs`, `Qms` | free-air values; never `f ct` or `Qmct` |
| Sd | `Sd` (cm²) | |
| Bl_p2, Bl_p3 | `Bl` | the box shows 2 decimals |
| Re_p2, Re_p3 | `Re` | the box shows 2 decimals |
| Le | `Le` (mH) | when present; `L2` and `R2` are not read |
| Mmd_p2 | `Mmd (Sd)` (g) | |
| Mms_p3 | `Mms` (g) | |
| motor_spec_type | | switched to `define_Bl_Re_Mms` when `Mms` is found |
| Vb | `Vbox` (l) | when present; enclosure type then switched to closed box |

Left as they are: Le when LPM gives only the Leach `K` and `n` (no approximation),
Xpeak, Rext, Qa, Ql (no LPM equivalent found), dead mass, coil and motor geometry,
excitation and system fields.

- `Series resistor` is not read, whatever its value, and never copied into Rext. It
  is the measurement resistor entered on LPM's Method page, which LPM takes out of
  the measured DC impedance, so the exported Re is the driver's own (Klippel's docs:
  "The measured DC impedance comprises the series resistor and the DC voice coil
  resistance"). A resistor that was connected but not entered in LPM cannot be
  detected.
- Both motor pages are set directly: their pairs sync on `editingFinished`, which
  `setValue` does not trigger. Mmd and Mms both come from LPM, so their difference
  is LPM's air mass, not the app's formula.
- The results display of Bl stays at `:.4g`.

## Parser (`utils/klippel_lpm.py`)
- `parse_lpm(text)` returns the parameters found, in SI units, keyed `fs`, `Qms`,
  `Sd`, `Bl`, `Re`, `Le`, `Mms`, `Mmd`, `Vbox`. Raises `ValueError` when none is found.
- Rows are matched by name (lower case, spaces removed) and unit, not by position.
  A row with an unknown unit, a value that is not a number, or a value that is not
  positive is left out.
- Section-aware: a value from a section whose header does not contain "BOX" wins
  over an in-box one, in any section order. Rows that only exist after the in-box
  header (Vbox, Sd) are read from there.
- Handles decimal commas, CRLF, missing rows and section order. The micro sign
  needs no handling: no row with a µ unit is read.

## Example data
Kept in `private/klippel-lpm/`, which git ignores: `new 4/5/6.txt` hold real measurements
that must not become public. The tests use invented values. Tab-separated text (name, value,
unit, description), UTF-8, CRLF.
- `new 1/2/3 - randomized.txt`: free air only, no section headers. Randomized and not
  self-consistent (in example 2, Mms is lower than Mmd): parser tests only.
- `new 4.txt`: measured in a sealed box. Self-consistent: fs, Qms and Qes recompute
  from Mms, Cms, Rms, Bl and Re within 0.2 %, and Vact = Vas·Vbox/(Vas+Vbox).
- `new 5.txt` (free air) and `new 6.txt` (in box): inductance model with `Le`, `L2` and
  `R2` instead of `K` and `n`.

Export format, from `new 4.txt`:
- Two sections, `***** DRIVER *****` and `*** DRIVER IN BOX ***`. Re, K, n, Bl, Qtp,
  n0, Lm and Lnom appear in both.
- The in-box section has its own labels: `f ct` (with a space), `Mmct`, `Rmct`,
  `Cmct`, `Kmct`, `Qmct`, `Qect`, `Qtct`, `Vact`, `Lambda ct`, `Cmect`, `Lcect`,
  `Rect`. `Qmct` and `Qect` are described as "in free air", but they are in-box values.
- `Vbox` (l), `Series resistor`, `Sd`, `rmse Z` and `rmse Hx` come after both sections.
- Mmct = Mms and Rmct = Rms, so the free-air values look derived from the box
  measurement with Vbox. Kmct − Kms agrees with ρc²Sd²/Vbox within about 2 %.
- Units vary: `Lambda s` has unit `N/A` in `new 4.txt` but none in examples 1 to 3.
  `(using laser)` appears in different sections in different files.

## Open questions
None.

## References
- https://docs.klippel.de/db-lab/transducer-parameter-identification/lpm/lpm.html
- https://klippel.de/know-how/measurements/transducer-parameters/parameters-of-the-enclosure.html
