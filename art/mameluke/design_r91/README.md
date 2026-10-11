# Mameluke scale upper-outfit fit — R91

The author reports low shoulders and a head that appears displaced relative to
the scale suit. R90's neckline-only change did not correct this broader fit.
Its native file, media and commit `262f2e3e` are preserved, not compounded.
This candidate starts from R89, commit `2d3e436e`.

Actual pre-full-suit R85b versus R89 inspection confirms the original head mesh,
head object world matrix, whole rig rest/pose signature and rig world matrix are
identical. The previous outfit is a preservation and visual comparison, not a
claim of certified anatomy. Nordwar's human-authored scale suit remains the
source, with its original topology, UVs, weights and worn PBR maps.
Attribution remains CC BY 4.0, Fantasy scaled armor by nordwar:
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276

`probe.py` and `before.py` record actual anatomy and matched original views.
`selection.py` projects the actual 280 vertices per shoulder-cap selection and
unchanged Head anchor onto original native side images. It is a diagnostic
overlay, never a texture or sprite edit. The overlay was prepared after the
in-memory trial but before the guarded native save; the sequencing omission is
recorded in `INCIDENT.md`.

`fit.py` translates all three layered islands of each pauldron rigidly upward
to the previous shoulder-crown envelope. It lifts upper coat and adjoining
sleeve fabric (including 22 adjoining bracer-top vertices) with smooth falloffs
toward fixed waist/cuffs. A smaller collar
width/forward adjustment travels with the upper coat. Actual current linear
skin transforms convert world deltas into bind coordinates and are checked
against Blender's evaluated geometry. No joint, head, hand or pose adjustment.
All 10 R89 material binding sets remain intact.

`trial.py` renders five in-memory native views. `build.py` guards all other
meshes, object/attachment states, rigs, original actions, materials and packed
images before editing, then saves/reopens and repeats verification. It checks
all 61 integer frames of the active idle for finite, stable topology; this is
not a full-action contact check. `render.py` renders fresh saved-native sides,
quarter and complete mounted model. Native Cycles with hoplite-b sprite lights,
12 CPU samples, 640px close views and 800px full view. `compose.py` only arranges
and labels these actual images, with matched source views.

Repeat headlessly: `run.ps1 -Stage trial -Tag UNIQUE`, inspect all images;
then `-Stage build -Tag UNIQUE`, `-Stage render -Tag UNIQUE`. These entries
reject existing output files and always derive from the frozen R89 source.
Use the bundled Python for `selection.py`, `compose.py` and `finish.py`.

This is one static upper-outfit fitting candidate, author review pending.
Full-action garment clearance, all team/horse/loadout gallery, mounted bow
audit, sprites and game integration remain open. Nothing installed.
