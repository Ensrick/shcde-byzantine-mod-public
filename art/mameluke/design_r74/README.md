# R74 relaxed mounted idle

Complete separate 3.6-second relaxed loops for the saber and lance Mameluke.
Horse motion comes from the actual original Quaternius CC0 `Idle` action.
Rider motion is an inherited local mounted spine/head adaptation, not human
mounted mocap. The current R69 appearance and original R42 native carry fists,
limb bases and guarded joints are protected. The rider seat follows the horse
Torso2 transform; the original shoulder/head movement adds gentle fidgeting.

Grip lesson for later units: a socket belongs to a particular weapon mesh
revision. Record the palm-relative mount and the local center of the actual
handle together; an old mount combined with a newer handle can put a shaft
through the wrong part of the hand. Retain the negative fixture and require
the same measured contact gate to reject it before accepting the corrected
rigid mount. Bone origin alone is not a palm socket.

Lance carry uses the exact original palm/shaft axis, translating the intact
pole so the previously corrected R67 sleeve sits at that palm. Saber carry
uses the original source grip. The lance loadout keeps the matching original
saber sheathed; its visible geometry is filtered through the existing native
stow modifier. No fingers are posed or deformed. Existing original meshes,
UVs, weights, materials and action keys are checked after saving/reopening.
Only the accepted 32 lance sleeve vertices and dedicated derived live-fit
saddle underlap are exceptions, explicitly recorded in the receipts.

Reproduce using the existing headless `art/varangian/gear/run_blender.ps1`
wrapper in shcde-byzantine-mod, with absolute script paths in this folder and
`-ScriptArgs loadout=saber` or `loadout=lance`:

1. `idle.py`: five equipped phases plus native three-angle fitting probes.
2. `bake.py`: 289 full-pose half-frame samples; native keys, save/reopen, 289
   pose/visible-underlap comparisons and 73 equipped geometry/guard checks.
3. `render.py`: reopen saved actions, check render-only detailed bow against
   shield/active weapons/hip kit/floor at 73 phases; render 72 native phases
   from each of three fixed cameras, checking render never resets either rig.
4. `compose.py` with bundled Python: framing gates, fixed complete-loop crops
   shared by both loadouts, three-angle timed GIFs and full phase sheets.
5. Inspect all phase sheets and critical actual native PNGs. Record authoring
   self-review separately from the author's pending approval, then package.

Wait for each writer to finish before opening its outputs. Source hashes and
helper dependencies are frozen in intake/recipe receipts. New big native data
is on owned C: paths because D: is full. Licensed detailed bow is a local
render-only substitution, never saved or distributed. The Downloads archive
is a local checkpoint; external original textures and helpers are not bundled.

Numerical passes are sampled, not continuous clearance or proof of natural
motion. This review covers the current ruddy/gold palette and two plain-weapon
loadouts only. Other finishes, pennons, alert idle, cheer, locomotion, sprite
export, runtime and game acceptance remain separate. No game/Steam/desktop
interaction or deployment. Shared writes only append WORK_LOG and owned
X-MAMELUKE-01 evidence; shared statuses remain open.
