# Vanguard celebration approval and eight-facing diagnostic

The author approved the complete R119 corrected sword/shield celebration:
“Ok, good, next?” on2026-10-08. The exact scene hash and review commit0bb8bc0a
are bound in r119_approval.json. Frozen R119 source/media remain unchanged.

The next check is all eight native-facing angles under the implemented
sprite camera: orthographic30degrees,57.37pixels/metre, fixed384px canvas and
ground pivot(192,144) from bottom-left. Character turntable is(3-facing)*45deg;
camera/lights never orbit or follow the hand. Source/root scale and approved
action remain unchanged. Existing red materials are shown for this diagnostic.

render.py loads only the existing production renderer's geometry definitions
(see SETUP_INCIDENT.md for its unconditional CLI import trap). Active-scene
mesh selection avoids counting unlinked mesh datablocks, as found in R118.
It renders42phases in each of8facings=336images, including complete recovery,
at8CyclesCPU samples. It records all-frame body/shadow bounds and camera pivot,
and refuses clipping or an empty geometry selection. It never saves the scene.

compose.py uses the existing finish_sprites.shadow_coverage triangle union at
3x resolution, projected shear(0.035,-0.09), black opacity149/255 under the
unchanged beauty. It refuses alpha-border clipping. Every phase/facing shares
one measured crop and ground pivot; no per-frame or per-direction resizing.
The eight-facing board shows1x pixels; the additional raised-frame PNG is2x
nearest-neighbor for close inspection. GIF decoded pixels/timing are compared
to all42composed boards, totaling3500ms per loop.

This is offline camera/readability evidence and a proposed facing review,
not a packed game atlas, native66-to70 migration, team-color mask validation,
Cheer route, relaxed-idle transition or installation. Those requirements remain
open. Corrected complete digging still depends on the Hoplite's current work;
DIG_CURRENT R34 is only an unapproved initial-stance reset and must not be
represented as a transferable complete digging action.

To reproduce: headless Blender render.py, bundled Python compose.py, inspect
all complete contact sheets plus the raised frame, then record.py. Output
folders refuse overwriting existing renders/media. Scripts and receipts bind
the unchanged R119 source and exact camera config hash. No desktop/game use.
