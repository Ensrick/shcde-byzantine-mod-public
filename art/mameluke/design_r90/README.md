# Mameluke existing scale neckline fit — R90

R89 is the immutable source, not R87's withdrawn donor fitting. R90 raises and
widens the existing padded collar and adjoining upper garment rim around the
current head's lower boundary. Outer shoulders, arms, waist, boots, head,
helmet, fists, mounted equipment, horse and original actions remain unchanged.
No new neck tube, body remapping or uniform whole-suit scaling.

`probe.py` inventories actual fitted components, bounds, weights and anatomy;
`inspect.py` renders the exposed original head/garment interface. `fit.py`
selects the 261-vertex original padded collar plus adjoining non-arm upper
garment vertices, with smooth lateral falloff to fixed outer shoulders.
It always derives coordinates from recorded R89, so edits cannot compound.
Original worn Nordwar PBR, gold/silver trim and all ten appearance sets remain
intact. CC BY 4.0 Fantasy scaled armor by nordwar retains its attribution:
https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276

The first collar-only fitting lifted the collar away from the rear coat lip.
Its recipe, logs and actual images are frozen in the incident record. Current
R90 adjusts the adjoining lip with it. `build.py` preserves source structure,
UVs, weights and all non-selected coordinates, original material graphs/packed
images, rig/actions/attachments, then repeats checks after save/reopen. It also
switches all ten saved appearance sets. The bounded front-opening ray test
runs RED on actual R89 triangles before the candidate; its coverage does not
certify all skin contacts or every animation.

Headless repeatable entry: `run.ps1 -Stage build -Tag UNIQUE`, then `-Stage render
-Tag UNIQUE`. Bundled Python `compose.py` labels/arranges actual native Cycles
frames only. Matched cameras and hoplite-b sprite lights use 16 CPU samples,
640px diagnostic views (R89 used 800px); compositions resize for equal framing.
All author-facing images require self-inspection, followed by author review.
Original front lacing slit remains a source detail. Complete-action fit,
variant gallery, sprites and game integration remain open. Nothing installed.
