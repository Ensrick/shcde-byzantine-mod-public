# Exact-source helmet render border

This is an isolated production aid for the Hoplite's shinier iron helmet. It
does not edit the approved model, actions, full renderer, installed game, or any
team-colour mask. Blender renders the **full posed scene** with the exact
64-sample Cycles settings but limits pixels to a camera-space rectangle around
the evaluated helmet mesh. The rectangle follows every action/facing, including
a fallen body, and has a 70-pixel margin. Workspace Python then splices that
rectangle into the matching approved raw beauty and copies its full raw team
mask. The renderer still writes the shadow geometry for verification.

`compose_border.py` refuses a frame if its alpha changes, the rectangular edge
would be visible, the mask alpha disagrees with the baseline, or the shadow
points/topology differ. It checks every outside-rectangle pixel unchanged and
writes `helmet_border_audit.json`. A measured Cycles one-sample exception may
restore up to two baseline antialias pixels per frame only when alpha differs
by at most 4/255 and the pixel is demonstrably outside the helmet: at least
20 pixels from its projected mesh or explicitly in the raw shield/spear mask.
RGB differences are limited to 2/255 generally, 3/255 for masked props, or
32/255 for a masked prop at alpha 12/255 or less. The audit counts every such
restored pixel. Larger or ambiguous changes still fail.

The method was compared with a complete 64-sample full-scene helmet-gain-4.2
render: **240/240 alert beauties and 240/240 raw team masks were pixel-exact**.
The audit is reproducible with `check_gold_alert.py` after building the ignored
`composite_alert240` sample. Death p24 f3, B3 idle, B4 arrow death, one B4
phase-4 reach facing, and two private dig frames were separately smoke-tested.
Three B5 C rest samples (phases 1, 16, 32 across three facings) and three dig
samples (phases 1, 9, 15) also matched full-scene beauty and mask pixels.

Use Blender 4.4 headless. For a full track, run from the repository root:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 `
  --python art/hoplite/sprites/candidates/helmet_fast_path/render_border_composite.py -- `
  --driver dig --baseline-raw runtime/preview/out/hoplite_team_colour_dig/raw `
  --out art/hoplite/sprites/candidates/helmet_fast_path/composite_dig120 `
  --base-config art/hoplite/sprites/candidates/helmet_shine/out/configs/sprite_config.steel_42.json
```

Drivers: `alert`, `dig`, `rest`, `b3`, `b4_arrow`, `b4_melee`. They accept the
corresponding official wrapper's flags after the candidate flags. Main must be
split: B3 core excluding arrow/melee uses
`runtime/preview/out/hoplite_team_colour/raw`; B4 arrow uses the same root;
**only the 24 phase-4 B4 reach frames** use
`runtime/preview/out/hoplite_b4_melee_v3/raw`. Do not render the other B4
melee phases into the approved main atlas. B5 rest needs its own complete,
approved same-pose raw baseline and `--all-facings --action-source ...
--action-name ...`; the old B4 rest raw must not be used.

If a handful of frames hit the rectangular edge, rerender only those keys into
a separate candidate root with `--border-pad 90`. `merge_border_overrides.py`
copies the complete original root to a fresh directory, substitutes those
validated wider borders and their ROI records, and reruns the full compositing
audit. The tested B5 C rest needed this for one frame; the merged raw root
passed 256/256 checks without rerendering the other 255.

The output root contains `raw/<group>` with composited beauties, copied masks,
shadows and `frames.json`; `border/<group>` contains the confined Cycles
renders. This script does **not** run `finish_sprites.py`, the approved 0.90
team-paint postprocess, atlas packing, or an installer. Those steps belong to
the helmet candidate integration and require complete frame/slot validation.
