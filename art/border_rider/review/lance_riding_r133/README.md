# Border Rider R133: spear-and-shield riding

**PROPOSED for author review. Not exported or installed.**

The rider carries the approved level lance-ready grip with the round shield on
his left forearm. The bow stays inside the approved horse-mounted saddle case.
The complete approved gallop drives the horse, rider seat and legs; the upper
body retains the approved R130 ready pose. The original hands, joint limits,
body geometry, textures and team materials are preserved. There is no weapon
draw, stow or catch animation.

- [Full riding loop, quarter and game cameras](spear_riding_r133.mp4)
- [Six angles](riding_angles_r133.jpg)
- [Four gait phases](riding_phases_r133.jpg)
- [Remaining work and current states](TODO.md)

## Inputs and scope

The horse/lower-body source is the approved R109/R80 gallop, sampled through its
existing native saddle transport. The upper-body and lance grip source is the
first ready frame of `review/head_target_r130/approval.json`. Equipment comes
from that same equipped R130 scene: round Sentinel shield, Mameluk saddle case,
cased cavalry bow, rolled lip, braced string and both suspension straps.

The accepted R130 settled lance cape is transported by the chest as a starting
pattern. It is then simulated afresh with native Blender cloth: gravity, zero
wind/turbulence, original pin layout and unchanged fit limit. The loop joins
adjacent simulated cycles with the established 3D fitting process. This is a
review render of one horse coat and one shield pattern, not a full variant bank.

No source checkpoint, another unit, sprite atlas, game file or runtime was edited.

## Checks and limits

- `saved_audit.json`: reopen both the failed mount and corrected native candidate;
  the bow-case transport regression fails the former and passes the latter.
  Forty-nine whole/half poses preserve forty finger controls and native joint
  constraints; fifty original mesh records are unchanged. Twenty-five complete
  horse surfaces match the approved R109 source. Spear and shield remain attached.
- Fresh cloth and the chosen loop have zero measured crossing triangle pairs
  with armor, arms, horse, spear, quiver and shield. The loop has an exact seam
  and unchanged collar pins; its largest deviation from the raw simulation is
  approximately 26.8 mm. This is a disclosed 3D loop fit, not untouched physics.
- `riding_loop_saved_audit.json`: reopened cloth cache, material/texture signatures
  and twenty-one protected captured displays pass the existing pipeline audit.
- `complete_equipment_receipt.json`: curve-based lip, string and straps are
  retained in the final assembly. Every original visible surface remains exact
  across all twenty-five loop phases. These four rigid details were added after
  the fresh bake and have zero measured contacts with the resulting cape. They
  were not separate cloth colliders.
- Final previews use native Cycles and the sprite pipeline's actual lights and
  materials. There is no image generation, repainting or synthesized motion.

These are scoped source checks, not author acceptance, game compatibility,
balance verification, or proof that every possible contact is absent. Slower
native playback, the complete directional/layer/variant export, other equipment
states and live gameplay remain open. Review the whole horse, lance clearance,
seat, shield and cape in the supplied loop before exporting.

## Reproduce headlessly

Run from the repository root with Blender 4.4, Python with Pillow and the current
private licensed source scenes. `_work/` is ignored and may be a scratch junction.
The saved donor scene paths and hashes are in the receipts; they are not bundled
with this public review. Use `art/varangian/gear/run_blender.ps1` with the caller's
Blender path. The wrapper accepts `-Script`, `-Blend`, `-Tag`, `-ScriptArgs`.

1. Run `build.py` on the protected shared humanoid uniform-scale scene. Its
   required source context is explicit; factory startup alone is insufficient.
   The optional `--reuse-gait` reads the retained first R133 native sample only.
2. Run `verify.py` from a fresh Blender process. The retained failed mount is
   required for the RED/GREEN regression, not as the final equipment source.
3. Run `cape_input.py`, then `prepare_refit.py` with Python. The scoped helper
   changes only the initial cloth pattern and helper import location. The same
   fit guard, solver settings and contact checks remain.
4. Open the native candidate and run `cloth.py -- capture`. Open the resulting
   `segmented/riding_shot_capture.blend` and run `cloth.py -- refit`.
5. Open `segmented/riding_full_cycles6.blend` and run the established
   `probe_loop_cycle_r94.py -- riding_shot lance_riding_r133`; then run
   `cloth.py -- loop 3`. Cycle three was clear and had the least loop adjustment
   in this capture. Recheck this choice if any input changes.
6. Run `verify_mantle_r89b.py -- riding_loop lance_riding_r133` on the loop scene.
   Run `complete_case.py` separately to retain all curve-based equipment, then
   open its complete scene and run `render.py`. Run `compose.py` with Python.
7. Inspect the completed media and receipts; obtain an author verdict. Sprite
   export and deployment are subsequent tasks, not implicit parts of this run.

## Pipeline corrections retained

The first mount used a newly loaded object's unevaluated world matrix. The
corrected builder records the donor's actual evaluated world transform before
library loading. Equipment now follows the actual bone at subframes using
native constraints, rather than interpolating a separate approximate mount.

Verbose object prefixes exceeded Blender's name capacity and obscured shield
roles in the capture. The new objects use short explicit shield-role names.
The initial raw cape cut failed the unchanged 90 mm pattern-fit guard; it was
replaced by the already approved settled lance cape, which needs zero initial
fit displacement. Failed scenes and metrics remain in the ignored scratch
archive; their relevant evidence is recorded alongside this review.

Curve objects are part of the equipment inventory too. `complete_case.py`
explicitly requires all four curve-based pieces, converts their evaluated
surfaces with the original materials and verifies their complete-loop clearance.
