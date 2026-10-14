# R1 comparison capture failure

G63 ended with native/caller exit1. Its original recipe/freeze, process logs and
saved material candidate remain preserved. Source verification, exact allowed
shader delta and native saved reopening passed. No comparison PNGs or completed
material proof were produced, so the candidate was not handed to the cape stage.

The concrete failure is `build_gold.py:217`: `RenderSettings.stamp_note` does not
exist in Blender4.4. The existing frozen EEVEE renderer uses `stamp_note_text`.
This is a capture API error, separate from material appearance and model quality.
The initial offline compile missed it because compilation does not validate RNA.

`build_gold_v2.py` runs the unchanged frozen pipeline with exactly that single
attribute replacement and checks the native RNA property before construction.
It retains the same shader parameters, protected-source checks, native save1,
saved-reopen verification and same-light EEVEE32 before/after pixel checks.
It uses a fresh output directory. The failed source is retained as the native
RED reproducer. A clean complete corrected capture and visual review are still
required; no actual GREEN or author acceptance is claimed here.
