# Border Rider R136: saddle equipment and spear idles

PROPOSED 3D previews. Author review pending; no sprite export, installation or
game launch. The R135 author-approved riding checkpoint remains untouched.

## Review

- `spear_relaxed_r136.mp4` / `.gif`: complete relaxed seated loop.
- `spear_attentive_r136.mp4` / `.gif`: upright lance-ready attentive loop.
- `spear_idle_angles_r136.jpg`: both poses at three cameras.
- `equipment_states_r136.jpg`: riding, three thrust heights, drawn-bow riding,
  bow rest/selected and cheer.
- `standing_aims_r136.jpg` / `moving_aims_r136.jpg`: all eight relative bow aims.
- `death_equipment_r136.jpg`: release and ground endings for both deaths.

The videos show the whole horse at quarter, saddle-case side and sprite cameras.
They sample the native 30 fps scenes at 15 fps without synthesized frames.
Lighting, materials and all character pixels come from Blender's native render.

## What changed

Thirty current action/source copies use the R135 approved inward/aft case,
rolled lip and flat leather suspension. The bow and braced string are inside
the case for lance actions; drawn-bow actions retain the empty saddle case.
Native sources attach through the horse's actual Torso2 transform. Frozen
sources capture the fittings on the exact existing saddle display clock.

Death is special: the saddle holds the equipment until release, then the
original Bullet drop supplies the motion. The new fit fades over twelve
release frames and reaches the original grounded case position. The original
loose suspension resumes after release. The drop gets its own complete clock:
the horse/body capture holds before the small equipment finishes settling.

Two new stationary spear-ready actions combine the existing complete R111/R28
seated rider/horse idle with the complete approved lance-ready arm chain.
The relaxed version keeps the seated fidget; the attentive version holds the
upright ready upper body over the same seated horse motion. There is no draw,
stow or manual melee/ranged-switch animation. The original forty finger controls
and the fixed limb lengths are preserved; no fist reshaping or limb stretching.

Each idle has a fresh native cape simulation, with the established settled
R130/R133 lance cape transported by the chest as the starting shape. Gravity,
zero wind/noise, existing pin layout, unchanged solver and fit/contact guards,
three seconds of settling and six complete idle cycles are retained. The final
loop blends adjacent simulated cycles in 3D; the maximum measured displacement
is 55.0 mm relaxed and 36.7 mm attentive. This is disclosed loop fitting, not
untouched physics or sprite editing.

## Evidence and limits

`inputs.json` binds the thirty original scenes. Per-action receipts bind the
saved copies and approved donor. Original mesh/UV/material/key records and
motion curves are checked after reopening; ten selected whole/fractional poses
also check protected evaluated surfaces and equipment/body contacts.

`bank_attachment_audit.json` checks both actual strap endpoints at every whole
and half frame before release; the death final case is compared vertex-for-vertex
with its original ground ending. `native_idle_audit.json` reopens both native
idles and checks 641 whole/half phases each for fingers, grip, limb length,
attachment and loop closure. `saved_cloth_audit.json` checks captured display
preservation plus actual cape/equipment intersections and strap endpoints at
641 whole/half phases per equipped idle. Native cape-loop receipts additionally
check all 321 complete phases against armor, arms, horse, spear, quiver and shield.

These are scoped checks. They do not prove arbitrary human anatomy, continuous
unsampled collision freedom, runtime assignment, variant completeness or game
acceptance. This round previews one horse coat and shield pattern. Remaining
coat/shield combinations, full sprite facings/layers, gameplay hooks, export and
installation remain open. No existing approval is expanded by these results.

## Reproduce / continue

1. Verify the private source files against `inputs.json` and the R135 approval.
   Preserve the approved sources and use a new output revision for a rerun.
2. `propagate.py` builds owned action copies; it refuses to overwrite an existing
   candidate. `BR_R136_TAG` selects a fresh candidate suffix. Do not overwrite
   the R136 receipts while another run is active.
3. `build_idles.py` requires the uniform-scale reference scene as the initial
   Blender input, then combines complete source poses into new native actions.
4. `run_idle_cape.ps1` uses the final successful path: capture, then
   `cape_stage.py refit_seed,<kind>` on that capture, then
   `loop_last,<kind>` on the saved six-cycle bake. A failed last-cycle contact
   check must stop; `probe,<kind>` can select another verified adjacent cycle.
   Do not increase fit or collision thresholds to make a failed pose pass.
5. Run the saved-scene audits, then `finalize_idles.py`, `render.py -- idle`
   and `compose.py idle`. `render.py -- bank` and `compose.py bank` make the
   action overview. All Blender runs use the hidden headless wrapper.

The actual source/candidate/media hashes and failure evidence are in the review
manifest and `INCIDENTS.md`. Approval must identify the exact shown candidate.
Do not use these previews as a claim that game-ready atlases are installed.
