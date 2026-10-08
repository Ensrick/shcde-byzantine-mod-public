# Icon Bearer: sword-and-standard cheer

**Scope:** author, 2026-10-07: “raise his sword a couple times”, “for cheer”,
and “Maybe wave the banner a bit too at the same time actually”. Work is a
separate 3D review candidate. Nothing is exported or installed in this round.
I-11/U-ICO-11 remain open until the animation and exact-unit developer playback
are accepted in game.

## Protected sources and reference

- Current accepted equipment/cloth checkpoint: `icon_bearer_cape_r85w_LOCAL.blend`,
  SHA256 `8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53`.
  Accepted planted alert action in that scene: `IB_Alert_Vertical_R48` (also used
  by the current approved R89 idle). Existing actions, meshes, rig bind pose,
  original fingers and sword/standard palm mounts are protected.
- Human-authored reference: Kay Lousberg's KayKit Adventurers Knight, full
  `Cheer`, source frames0–50 at30fps. Actual source contains **two pumps**; do
  not repeat the clip twice and accidentally make four. Local source/licence:
  `art/reference_workflow/sources/kaykit_adventurers_1_0/`, CC0-1.0, existing
  CREDITS entry. Knight SHA256
  `60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168`.
- Original donor was inspected in five fixed cameras over its complete motion,
  including entry and recovery; local audition under
  `art/reference_workflow/cases/icon-bearer-cheer-donor-20261007/`.
  Diagnostic donor shading is not the production appearance review.
- Production preview uses the protected scene's Cycles lighting/materials and
  the accepted R96 team treatment: neutral albedo multiplied by.374 and the
  player's linear colour, full-strength mask. No image generation/editing.

## Current candidate construction

R5 follows the full source's two-pump height trajectory on a fixed-length native
arm beside the head. Modest donor chest/head movement accompanies it. Feet stay
in the approved planted idle. The left arm and standard move together through
two small outward waves; neither weapon slides through its palm. The complete
source is retimed to3s, with entry/recovery included. No hand/finger geometry or
hand-local rotation is changed to manufacture a grasp.

Cloth is **fresh native Blender physics**, with the accepted R85W cape and R84D
banner recipes. Enabled colliders include the actual moving padded sleeves,
scabbard and a closed ground box. Weighted pendant cages and the conforming
eagle print follow the simulated fabric. There is no post-bake projection,
filtering, rest-frame blend or painted sprite motion. `bake_cloth.py` pins the
shared recipe hash and requires an explicit physics-reference location.

## Retained probes / self-review

- R1 direct donor arm directions were rejected before any author preview:
  the different source grasp brought the sword across the chest. Donor rotation
  assignment alone is not an equipped adult retarget. The isolated body receipt
  remains in the local review root.
- R2/R3 requested wrist travel exceeded this rig's measured two-link reach;
  the solver refused instead of stretching a limb. They produced no saved
  candidate. The correct endpoint was reduced to remain inside actual reach.
- R4 preserves the starting elbow branch by easing its outboard guide from
  the original elbow direction, rather than snapping to a new guide at entry.
  The body probe was rendered in four cameras; its quarter view was inspected
  before bake, then all four production-motion views were inspected.
- R4's opposite second standard tilt dipped17.59mm beneath its approved ground
  baseline. The reopened floor regression rejects it. R5 uses two smooth outward
  waves instead, retaining the grip: its181 half-frame body samples pass at less
  than one nanometre below the baseline. Native cloth is freshly baked again;
  no R4 cache is reused.
- Read `audit.json` and `media_receipt.json` for actual saved-scene coverage and
  review result. Half-frame transforms are checked separately from sampled
  triangle contacts. These are local checks, not clinical ROM certification.

## Saved R5 checks / remaining visual detail

Self-audit by Sol; no independent reviewer or author acceptance is implied.
271 half-frame transform samples and70 equipped contact poses cover the full
gesture plus45 settling frames.32 original visible meshes and the bind rest are
unchanged; palm mounts/foot matrices have zero measured drift, original fingers
remain within1.8e-7 matrix error and fixed limb lengths within2.1e-7m. Sampled
blade/body/gear/cape and banner/helmet surface crossings are zero. These triangle
tests do not measure enclosed volumes or guarantee continuous collision.

The rendered cape has up to12 triangle-pair crossings with the **brown shoulder
padding at its sewn right shoulder edge** during each lift (frames100/102 and
138/140). `contact_locations.json` locates these; every involved cape triangle
has at least one original sewn vertex. This is a small local garment-boundary
overlap, not a free-hem collision or an all-clear result. It remains disclosed
for author review; no geometry projection or hidden acceptance is applied.
The separate unthickened native-cloth check has **zero** crossings at all four
problem poses. The measured rendered contact therefore comes from its2mm
Solidify thickness meeting the padding, not the raw simulated fabric crossing
through the shoulder. This does not measure penetration depth.

The view includes the full3s gesture and1.5s settling before recovery to the
installed idle. A future export must use the complete85–220 presentation
window, not stop at body frame175 with the cape still moving. Cloth does not
have mathematically exact periodic closure: this is a one-shot cheer, and its
final drape/idle join still needs sprite-scale and live review.

## Reproduce headlessly

Use Blender4.4, the repository's headless runner and a fresh absolute output
folder. `REVIEW_ROOT` denotes the local review archive reached through
`art/icon_bearer/final_scenes`; it is not a path embedded in scripts.

1. Run `build_victory.py --source REVIEW_ROOT/icon_bearer_cape_r85w/icon_bearer_cape_r85w_LOCAL.blend --out NEW_OUTPUT`.
2. Open `NEW_OUTPUT/NEW_OUTPUT_NAME_INPUT.blend` headlessly and run
   `bake_cloth.py --physics-reference=REVIEW_ROOT/icon_bearer_free_cloth_r83f/physics_receipt.json --cape-sleeve-colliders --cape-scabbard-collider --ground-collider --settle-drag --settle-cape-only`.
3. Reopen the resulting `NEW_OUTPUT_NAME_LOCAL.blend` for
   `audit_victory.py` and `render_victory.py --out NEW_OUTPUT/frames`.
4. Use Python/Pillow: `compose_media.py --frames NEW_OUTPUT/frames --out REVIEW_MEDIA`.
5. Inspect every decoded sheet and complete entry/raise/dip/raise/recovery,
   cloth settling and all angles. Record an author verdict against the exact
   scene/media hashes before sprite export.

Keep the saved LOCAL scene **with its matching blendcache directory**. Never
move the scene alone or reuse caches from a different motion. The final receipt
records every native cache hash. Sources are opened read-only; output is refused
if its versioned INPUT already exists.

## Following author approval

Render all eight facings with current team-mask/material flags into a dedicated
private victory bank, preserving the installed idle/travel/attacks/deaths.
Add an exact-GM209 developer Cheer route; the stock Healer's state7 is healing,
not victory. Native-menu callback selection and a bank's existence are separate
requirements. Verify the actual final sprite assignment, bank coverage and
unrelated stock/custom units before a committed, guarded game-closed install.
Retain current size. No victory voice line is requested.
