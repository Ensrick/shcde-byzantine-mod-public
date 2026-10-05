# R50: heavy walking physics and deeper team tint

Author request: heavy moving horse armor with no legs poking through, a little
headwind on the cloak, native cloth on the helmet plume, and deeper red team
colors rather than pink. This is an offline candidate, not installed art.

## Protected inputs

Current R43 mounted assembly and the exact registered Quaternius horse walk are
checked against their recorded SHA-256 hashes by `driver.py` and `capture.py`.
The inspected R49 gait recipe is reused for native horse motion, saddle travel
and distributed rider stabilization. All original arm, wrist and finger bases
and the existing weapon grip guard remain protected. R48 idle approval remains
separate; this correction does not approve or replace that clip.

Large reproducible scene/cache/render outputs live at
`D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50` because C: was
nearly full. Small recipes and receipts remain here. Do not delete or modify
other chats' scratch files to make space.

## Pipeline

From the repository root, use the hidden background wrapper:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/heavy_walk_r50/capture.py -Tag cat_r50_capture
$env:CAT_HEAVY_SETTLE='4'
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/heavy_walk_r50/native_physics.py -Tag cat_r50_setup -ScriptArgs @('--setup-only')
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/heavy_walk_r50/inspect_targets.py -Tag cat_r50_targets
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/heavy_walk_r50/native_physics.py -Tag cat_r50_native -TimeoutSec 1800
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' art/cataphract/review/heavy_walk_r50/audit.py
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' art/cataphract/review/heavy_walk_r50/close_cycle.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/heavy_walk_r50/render.py -Tag cat_r50_review -TimeoutSec 1800
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' art/cataphract/review/heavy_walk_r50/compose.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/heavy_walk_r50/build_preview.py -Tag cat_r50_scene
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/heavy_walk_r50/verify_preview.py -Tag cat_r50_reopen
```

`capture.py` evaluates all 32 phases of the actual 0.8-second native walk.
Body, all four legs, rider, saddle and helmet become animated collision proxies.
The barding's upper fitting Shrinkwrap remains enabled before capture; render
thickness and subdivision do not enter the native input surface.

`native_physics.py` creates actual Blender 4.4 Cloth modifiers, gravitational
mass, sewing regions, object/self collision and a constant front-to-back wind
with zero noise/turbulence. The cloak also collides with the simulated barding.
The fitted-rest trial runs four settling cycles before collecting a complete
final cycle (eight is the script default when the environment override is absent).
The current lamellar trial has distributed support for its tied rows,
stronger bending resistance and damping; it is not treated as free wool.
The plume has internal springs and a sewn root. Values are local trial settings,
not a validated universal physical recipe.

`render.py` replays the raw simulation beside the exact native walk, with
production Cycles/materials and Hoplite-b lights. Original fingers and native
horse poses are checked again after rendering. Leather boundary strips are
rebuilt from the very same simulated surface, including the front split; old
independently skinned strips are hidden. Subdivision and thickness are render
modifiers only. No post-bake collision pushout is performed. `close_cycle.py`
optionally removes only the measured end-to-start drift, with smooth
zero-end-slope weighting, into a separate loop cache. It refuses large drift,
records each maximum correction and added frame step, and hashes both caches.
This is an explicit animation seam edit, not raw solver output. The corrected
render surfaces receive the same all-frame anatomical collision check.

`colors.py` edits actual 3D team shader branches, preserving fixed white shield
ink, UVs, cloth/paint grain, metals and horse coat. Red and blue are reviewed
through the same renderer. No manual sprite masks or image-generation changes.

## Completed local review — author verdict pending

The final candidate has been inspected across all 32 frames of four cameras,
with front/back stills and deeper red/blue comparisons. The saved animated
assembly was reopened and checked against every cached cloth sample. This is
**PROPOSED**, not author-approved or installed in the game.

- All 33 geometry samples, including the repeated endpoint, have zero rendered
  front/rear barding intersections with the selected 4,482 horse-leg vertices
  and 7,838 triangles. This covers the displayed assembly and walk only.
- All 128 production renders retain the frozen pose exactly. Original native
  anatomical guards pass; protected source hashes remain unchanged.
- Approved object-linked lamellar materials and their required UV maps survive
  capture and final scene construction. Texture grain and fixed white ink remain.
- The explicit seam edit is separate from the retained raw simulation. Maximum
  drift corrections are 12.87 mm front, 27.39 mm rear, 62.87 mm cloak and 9.67 mm
  plume; maximum added frame steps are respectively 0.63, 1.34, 3.08 and 0.47 mm.
  Collision checks were run on the resulting loop, with no collision pushout.

Review media and the actual animated scene live on D:

- [Side walk](D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50/review/cataphract_heavy_walk_side.gif)
- [Quarter walk](D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50/review/cataphract_heavy_walk_quarter.gif)
- [Game camera](D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50/review/cataphract_heavy_walk_game.gif)
- [Cloak and plume](D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50/review/cataphract_heavy_walk_cloth.gif)
- [Red and blue](D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50/review/team_red_blue.jpg)
- [Animated Blender scene](D:/CodexScratch/shcde-byzantine-mod/cataphract/heavy_walk_r50/Cataphract_Heavy_Walk_R50_Preview.blend)

Evidence: `manifest.json`, `verify_manifest.json`, `loop_closure.json`,
`preview_scene.json`, `preview_reopen_check.json` and `review_receipt.json`.
Run `receipt.py` with the bundled Python after composing media and verifying
the saved scene to regenerate the file hashes and aggregate check results.
Other shields/loadouts, other actions, sprite team-pass calibration and game
integration still require their own checks and author review.

## Required review

- Every frame from quarter, side and cloak/plume close-up cameras, plus front
  and back stills; same-pose tint comparison and small-size color proof.
- Finite native vertices, frame steps and the raw end-to-start seam. A completed
  bake is not automatically a usable loop.
- Actual rendered barding against anatomical front/rear legs, upper/lower limbs,
  shoulders and feet selected by original native weights. Empty selections fail.
  The receipt states exactly which surface triangles were covered.
- Visually heavy lamellar, leg clearance, collar/shoulder clearance, plume shape
  and wind response without explosions or excessive flutter.

## Rejected trials and repeatable lessons

The first free-sheet trial is retained on D: in `rejected_free_sheet_trial`.
Its final cycle had maximum seam errors of 317 mm front, 379 mm rear, 76 mm
cloak and 164 mm plume. The rear armor folded too much and the plume collapsed.
Those files are diagnostic history, not a reviewable or accepted loop.

The second trial is in `rejected_supported_trial`; its corresponding seam errors
were 313, 411, 722 and 80 mm. Pins followed captured motion to within 0.00012 mm,
so broken sewing animation was excluded as the cause. Increasing air damping
while reducing the wind was insufficient and produced an excessive wind response.
The historical flat cloak pattern also has individual seam lengths up to 1.88
times the fitted garment's lengths. The current trial uses the actual fitted
rest metric, lower wind/air damping and stronger distributed suspension.

An early capture that disabled the upper fitting Shrinkwrap was also rejected:
it lost the approved rear crown geometry. `capture_inspection.json` describes
that obsolete trial and is not the current capture result. Current topology and
enabled fitting are in `capture_receipt.json`.

The original grid's crown rows were removed by its opening mask, so a new group
selected on those rows became empty on the front panel. Sewing must be selected
on the *evaluated simulation surface*, from actual surviving upper attachment
groups. The native recipe asserts a nonempty sewing region before baking.
Keep collision surfaces enabled in the dependency graph even when hidden from
rendering, and distinguish source, simulated and render-stage topology.

Final collision results and local visual review are recorded above. Author
verdict remains pending. No sprites, runtime behavior, variant pool or game
files are changed by this directory.

The fitted-rest trial before sewing clearance is retained separately. The raw
contact localization found five fully pinned rear-crown faces at Z=1.34–1.39 m
crossing the horse's upper hind shoulders. No Cloth setting can move a fully
pinned vertex. Current input sewing targets are fitted 45 mm outside the actual
horse surface at each native phase; the solver then handles free panels. This
is a recorded pre-simulation attachment fit, never a post-bake pushout.

Nearest-point fitting alone still left three fully sewn rear-crown faces crossing
overlapping upper-leg/body surfaces. The final crown input also uses a downward
ray to the outermost horse surface, plus the same 45 mm clearance. This prevents
the attachment from choosing a buried surface of the composite horse. Do not
confuse per-vertex nearest distance with clearance of the whole sewn polygon.

The coarse crown still spanned the convex shoulder between clear corners. Two
edge cuts were added only to the fully sewn crown; 2,162 vertices became 3,854.
All 32 captured phase coordinates and UVs interpolate through the refinement.
The lower curtains keep their original vertices. `inspect_targets.py` then
checks every fully sewn input polygon against the native leg surface at all
32 phases. This refined setup has zero intersections in that limited check;
the free panels and rendered subdivision still need their own output checks.
`physics_input.npz` is the resulting explicit solver input, distinct from the
original `capture.npz`; audits must use the matching topology.

Blender 4.4's BVH overlap uses a triangle intersection callback, rather than only
overlapping bounding boxes ([official implementation](https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/python/mathutils/mathutils_bvhtree.cc),
`py_bvhtree_overlap_cb`). A nonzero reported pair is therefore investigated,
with its actual anatomical selection and render geometry, rather than dismissed
as a bounding-box false positive.

Final material review caught an important capture error: `new_from_object`
retained mesh DATA material slots, while the approved R4 lamellar texture lived
in an OBJECT-linked override. The initial native meshes therefore rendered the
older procedural plate fallback. `capture.py` now copies effective source slots;
`render.py` explicitly restores them for the already simulated cache and asserts
that every required named UV map survives. This fixes appearance without altering
the checked geometry. Preserve effective object overrides when freezing any
future mesh; a correct UV array alone does not preserve the visible material.

The optional animated preview scene keys the actual rider/horse, carried props,
cloth and leather edges at 40 FPS. Native guarded XYZ controls must remain XYZ;
the original validator rejected converting them to quaternion channels. The
final scene retains every original rotation mode, and its unmodified guard is
checked at all 33 phases. Re-keyed world matrices differed by 3.8e-6 from the
frozen originals due to float32 transform-channel rounding (5e-6 numeric tolerance;
no joint-limit relaxation). `verify_preview.py` reopens the saved file and tests
all keyed cloth samples against the loop cache, separately from this pose check.
