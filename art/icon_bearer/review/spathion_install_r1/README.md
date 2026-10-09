# Approved R3 spathion game integration

Author approved equipped R3 and then requested installation with the exact
previous sword behavior. This is a rigid equipment replacement, not new motion.

The original eight action scenes are immutable. `prepare_asset.py --source
<approved R3 blend>` joins the approved evaluated pieces in the original sword
and scabbard local frames. `icon_bearer_spathion.py` swaps only those mesh
pointers in each temporary renderer scene, including the visible keyed death
drops and hidden baked rigid-body sword helpers. Original objects, parents,
matrices, action keys, visibility, native cloth collision helpers/settings and
cloth caches remain intact. The existing camera, scale, team masks, shadow,
timing and gameplay controller are retained. No other unit adopts this gear.

The derived blend and `asset.json` preserve the exact approved geometry and
materials. The previous gear and action scenes remain available for rollback.
Integration review covers every existing frame/facing, held/drop visibility,
complete atlas coverage, source hashes and the installed plugin/config bytes.
Visual acceptance of the new installation remains the author's task.

## Export-path correction

First smoke export used a relative `--out`. Blender wrote the PNG relative to
its process drive root, while the Python file check used the shell working
directory; the assertion stopped before a manifest or game write. The failed
log is retained as `smoke.log`. Repeat with an absolute output directory (the
runner resolves it before spawning Blender). This changes only the invocation,
not geometry or the shared renderer. `smoke_absolute.log` is the paired result.

## Death display and baked simulation

`IB_Spathion` is the visible keyed sword in both death scenes. The `_RB_Sword`
objects remain hidden, with an active baked rigid-body cache; their mesh swap
does not restart simulation. `death_cache_audit.json` verifies all 24 sampled
phases in each scene: every visible object matrix, all rig bone matrices and
all visible non-gear evaluated vertex buffers remain byte-identical before and
after the substitution. Baked state and hidden-helper visibility are retained.
Native cloth collision helper meshes and modifier settings remain unchanged.
No action scene or cache is saved or rebaked.
