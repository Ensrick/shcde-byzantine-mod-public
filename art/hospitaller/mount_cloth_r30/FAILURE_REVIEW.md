# Rigid Mounting Cape R30

OPEN, visual rejection of R29, not a runtime or installation incident.
Author: "The cape looks like a potato chip. It's not moving. What are you talking about?"
Self-review owner: Sol (ChatGPT Codex), 2026-10-07. No independent review claimed.

## Preserved Failure

R29 commit 59d2e51f, saved scene SHA256
`e36a6592d52b28a6da118bdcc3aff485fb05e1dca75b6924cd635f880376237c`.
Raw sample SHA256 `677dce48e19cf323b94e12de238aaab8671627e9adcfe7f0014fe3c682d83dfd`.
R29 manifest binds the two Downloads GIFs and complete audit/private evidence.
No files in that evidence chain are overwritten. No game operation occurred.

## Contract

| Requirement | Evidence needed |
|---|---|
| Loose, weighted, visibly deforming cape instead of curled slab | Native and rendered motion after removing rider/carrier movement; rear/side complete clip |
| Physically attached neckline, moving lower cloth | Nonempty seam-only pins, zero free-panel target weights, contact and attachment samples |
| Protected body, hands, sword/scabbard, shield and horse | Original R28 C pose/actions/equipment hashes and preserved R26 angle |
| Deterministic rendered playback | Saved frozen shape playback matches retained native samples, no live Cloth |
| No premature progression | Author verdict pending; no dismount, sprites, game, installation or blanket approval |

## Initial Findings

1. P1, observed: R29 review looks like a curled stiff sheet. Native simulation
   completion and moving world-space vertices do not establish cloth-like motion.
   The prior self-review accepted the wrong visual behavior and overstated it.
2. P1, reproduced setup: guided.py assigns every cape vertex a pin goal of at
   least .30 toward the old animated curled surface (.40 for mantle). This
   removes all genuinely unpinned free cloth. Causality to the visual failure
   remains to be measured before changing it.
3. P2, reproduced setup: .35 mass per cape vertex totals 473.55 solver units,
   not .35 total garment mass. Mantle totals 113.1. These inherited numerical
   assumptions were disclosed but not calibrated; do not claim realistic weight.
4. P2, missing gate: R29 world-coordinate step/RMS metrics included carrier
   movement. No deformation-only test rejected a rigid transported sheet.

Published facts: Blender's [Shape manual](https://docs.staging.blender.org/manual/en/latest/physics/cloth/settings/shape.html)
describes pin weights as target control and first-frame/rest-shape behavior.
The [5.2 ClothSettings API](https://docs.blender.org/api/5.2/bpy.types.ClothSettings.html)
defines mass per vertex and pin spring stiffness. Those facts inform diagnosis;
they do not validate a replacement recipe or an authored material calibration.

Next: measure real R29 saved settings and deformation, inject a rigid-motion
negative control, then test a small seam-only free cape with the same actual
equipped colliders. Preserve successful attachment/pose evidence separately
from visible cloth behavior. Do not replace failed review with a JSON pass.

## Diagnostic And Candidate Setup

Actual retained R29 native weights have zero genuinely unpinned vertices;
the free-panel setup gate is RED. Rigid-fit residual RMS is at most 33.39 mm
for cape, despite up to 258.6 mm departure from the old moving anchor surface.
This is limited deformation, not a proof of literal zero movement. An injected
rigid carrier translation/rotation leaves residual below 6e-14 m, so the new
diagnostic does not count rigid rider movement as cloth deformation.

R30 keeps the mantle unchanged and tests only the cape: 41 fully sewn points,
one 41-point soft seam row, 1,271 of 1,353 points actually unpinned. A nominal
.8 total solver mass replaces the inherited 473.55; lower bending stiffness,
internal/air damping and proportionally reduced steady wind are explicitly
recorded in the native setup. These are design assumptions, not measured fabric.
Native shape, displayed shape and visual verdict still need independent checks.

Trial A stopped before native setup/baking: a guessed wind object name was
absent. The correction selects the actual dedicated wind collection and asserts
exactly one WIND rather than guessing another name. No completed A cloth is
claimed. B retains the new setup, cache and raw samples separately from R29.

## Trial B Rejected In Self-Review

B scene SHA256 `8017c6b347a9478baa9b7b5011d30bbf23c21910b2687577cde199291ca57fa6`,
raw samples `05085369146a6613cd3c6abc656cfd91dea765a2e396a59923b9ddc1b25a873c`.
Native free-panel setup passes, and rigid-fit deformation RMS increases to
107.27 mm. This is NOT a visual pass: matched rear/side Cycles key frames
show the cape bunching onto the upper back. At frame 144 its hem mean is
2.064 m high, above the sewn edge mean of 2.008 m. No complete B GIF was
rendered, delivered, installed or promoted. Preserve the private setup,
cache, raw data and key renders; do not cure bunching by pinning the entire
sheet again.

Fresh B audits preserve all 209 materials and 47 packed images, 240 source
meshes, 105 actions and 78 bones; body and equipment pose differences are
zero over 287 half-frame samples. Frozen/native display difference is at
most 1.78 micrometers. Attachment drift is below 0.001 mm. Surface crossings
remain in all 61 tested contact phases, including intended and unclassified
overlaps. These preservation results do not approve the cape's shape.

Read-only inspection disproves the gravity-disabled hypothesis: scene gravity
is enabled at -9.81 m/s2, the cloth gravity weight is 1, time scale is 1,
shrink is zero and dynamic rest mesh is off. The next controlled C trial
changes ONLY wind response from .0002 to zero. C still bunches: its final
hem mean is 2.118 m, 110.3 mm above the sewn edge. Turning off wind does not
resolve this failure; do not blame wind alone. C scene SHA256
`7ffb0d3676aaa287b1a972778dd7c612fde339608d9959f4874ff725c0abb3aa`,
raw `8453c3b02fdb5ae9dcf36c07ffec6f085955f8d5bd49ce35eebc1542a4784490`.

D compares with C, changing only mass from .0005913 back to the inherited
.35 per cloth point. This is a solver control, NOT a claim that a cape
weighs 473.55 kg. The [5.2 solver source](https://raw.githubusercontent.com/blender/blender/blender-v5.2-release/source/blender/simulation/intern/SIM_mass_spring.cc)
scales air drag independently of vertex mass, while gravity force is
mass-scaled. B's large mass reduction with unchanged damping is therefore
not a consistent overall force scaling. Whether this explains B/C's visible
failure requires the controlled results. D is not a calibrated fabric recipe.

## Further Controls

D was also self-rejected in matched four-angle key renders. Its final hem
does drop 249.5 mm below the seam, but it still crumples during mounting.
Scene `ecba910b77bea43f0f95b122d32ff5f59fffb7fe80c51d4f9ceffa9ae6da572f`,
raw `2b41ed8f630c03e861e40108fdc9ebf43d3fe93e7bf9c7ca15687732e7422ec6`.
The mass control is evidence of changed behavior, not a cure or visual pass.

E disables only object collision versus D, leaving self-collision on. It is
DIAGNOSTIC only: the cape hangs farther (final hem drop 440.9 mm), but passes
through the rider. Disabling collision is not a production fix. Scene
`51a3b9a12a2e7f5688cef5dcde8521bab122662c37ee494cd83b88eef76d475e`,
raw `334ce926f5ae914f0de796c20b7a8d91b17afb240933919d260061e6105470a5`.
The D contact probe attributes crossings to the rider and mantle at the start,
and the mantle in later phases. Sewn and intentional underlaps are not yet
classified; these findings do not prove a collision-normal or rest-pattern bug.

F is the narrower control that should have preceded B: restore ALL original
material settings and headwind, retain the existing .45 seam transition, then
remove only the lower panel's target goals. Quality 24, collision quality 16,
body/equipment/mantle collision and rest behavior remain the same. B's multiple
simultaneous mass/material changes were an avoidable confound. F's visual
outcome remains pending; no trial is approved by a numeric deformation result.

F saved scene SHA256
`14e32d1b8bcd6ca85cf1db452f0d7b1a79cc8b83e8668bd9f283894c336d8234`,
raw `88beafa700d7e8d15e50cf280f612377897c1ff9bf7fd0daa067be4b20ea3507`.
Initial matched four-angle renders show the panel hanging at standing,
stirrup/lift and mounted phases rather than being packed above the back.
Final hem drop is 537.2 mm and shape-residual RMS is 73.96 mm. This limited
self-review permits a complete clip to be rendered; it does not close the
failure or approve the cloth. The unchanged mantle still has all-over goals.

## Lessons For This Recipe

- Preserve original material settings for the first unpinning control.
  Do not introduce mass, stiffness, damping and wind changes simultaneously.
- Report actual free-vertex counts and shape change with carrier motion
  removed. A successful bake or world-space velocity does not establish quality.
- Inspect the hanging panel in rear and side views BEFORE a full render.
  Free vertices can still bunch; increased deformation can still fail visually.
- Keep raw/native and frozen/display data separate. Verify source poses,
  materials, attachment and playback independently from visual approval.
- Diagnose layer contacts with classified sewn/underlap regions. Switching
  off collision is a control, not a cure. Do not assert collision-clean results
  from sampled crossings or collider correspondence alone.
- Bind recipes to their hash at execution start so later file edits cannot
  be misrecorded as the code that ran. Preserve failed variants unchanged.
