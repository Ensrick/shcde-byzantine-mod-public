# Lord shoulder, arm deformation, cape and leg reset R25

Author2026-10-10: "Fix that strange clipping on the left shoulder, other than
that it looks ok." The author also rejects leg color/flickering and asks to
restore default leg parts and use a new method, then adds that the cape should
flow naturally and the left arm/joints look deformed. R24 shoulder review is
FAILED; its prior proposed receipt is immutable. Carry pose is retained, not
permission to disregard deforming surfaces or physically invalid joints.

Frozen source: R24 commit `168b1e7524`, actual scene
`C:/CodexArtBackups/lord-varangian/shoulder_r24/layers_v1/B_native_continuous_sleeves.blend`,
SHA256 `bc52e5044eeb2b940959f83692e13f88117cc35df4c81bb6bd96e66a819e9256`.
No game installation was made; there is no new installed/game log evidence.
Sources and old reviews remain intact. All work is headless and scoped here.

## Actual diagnosis, not a limits-only claim

R24 checked the duplicated donor sleeve, but did not resolve the original
jacket/cape543–611 contacts. It also left the original jacket's short shoulder
tube over the restored full arm. Close-up isolated layers reproduce the ledge
and overlapping shoulder parts. The current rig already has active proximal,
hinge, twist and wrist constraints plus no-translation/no-stretch controls.
Those constraints protect those channels; they cannot fix overlapping sleeves,
poor skinning, cloth contact or guarantee all human poses.

The original whole arm is restored and continuous from R21. R25 hides the
redundant jacket rather than posing the shoulder or cutting away the elbow.
A second consecutive Armature modifier uses shared-input blending with volume
preservation only on non-grasp cloth vertices. The original hand/finger skinning
is retained exactly; the first six actual-pose comparisons verify no grasp
surface drift. Full-cycle checks are required before reporting this method
verified on the walking action. Raw mesh/UV, bones, limits and motions remain
unchanged. This case is not universal anatomical certification.

Reference: [Blender Armature modifier](https://docs.blender.org/manual/en/latest/modeling/modifiers/deform/armature.html).
The source documents volume-preserving deformation; the local protected-hand
blend and correction must be tested on this exact rig, not assumed from the docs.

## Leg reset and new material/preview method

- `Male_Peasant_Legs` returns to its actual original DATA material `MI_Peasant`.
- Leg faces of `Varangian_Armour_BG` use original `varangian_armour_bg` and its
 existing donor UV textures; the gold bracer material stays on arm faces.
- No recolored texture, projected world-space tint or whole-object armor
 override is applied to the legs. Default trousers are brown and greaves steel.
- R23/R24 GIFs quantized each frame separately. Earlier Lord documentation had
 already identified palette changes as a shimmer cause, but this packaging
 regressed that safeguard. A fixed palette across all frames and decoded pixel
 checks are required now; RGB/APNG source remains available to separate actual
 renderer behavior from GIF artifacts. This is one reproduced packaging risk,
 not proof that it explains every reported flicker.

## Fresh native cape

Rebuild a continuous Cloth modifier against the actual corrected equipped arm,
torso and leg colliders. Keep original actor action and rigid mace unchanged.
Use a separate whole-action clock only for native warmup, then reopen the exact
protected actor before adding a raw native replay. No old cape replay reuse as
a claimed new simulation, no noise, gusts or post-solve geometric projection.
Only the neckline is sewn; all other rows are free. Use measured flat fabric
rest geometry rather than the frozen curved drape as its rest shape.

| Requirement | Evidence required |
| --- | --- |
| Shoulder does not clip or show a second sleeve | Full actual front/quarter/side/rear views and cape/arm contact inventory |
| Arm remains human and continuous | Exact bone lengths/scales/native constraints; hands exact; full-cycle mesh deformation and visible elbow/joint review |
| Legs restored and no color flicker | Original DATA shader/UV provenance; constant assignment/topology; fixed-palette decoded review and full RGB source |
| Cape flows naturally | New361-step native solve,240 warmup; real replay/sample agreement and complete multi-angle motion review |
| Carry/rest of outfit preserved | Source hashes; original actions/bones/mace, fists, helmet and plate assets compared on saved candidate |

## Recipes and review state

`inspect.py`: exact source inventory and high-sample closeups.
`restore_probe.py`: independent default legs checkpoint plus isolated arm views.
`arm_setup.py`: single sleeve/hybrid cloth skinning and hand-preservation probe.
`cloth.py`: bounded native whole-garment simulation and exact raw replay.
Remaining audit/render/package recipes are kept here with actual output receipts.
Outputs: `C:/CodexArtBackups/lord-varangian/shoulder_legs_r25`.
Author review pending. No sprites, game/export/install or desktop control.

## Saved walking-cycle results

The final candidate is `native_v1/Lord_R25_Walk_Native_Cape.blend`, SHA256
`ae491780a446ff7c42036d4e226b63dd3d2e06679306fc8a855e78d49bf49860`.
Reopened actor comparison covers241 half-native walking samples:188 actions,
all bone transforms, source geometry/UV/deform weights and actual fist/mace
surfaces remain unchanged. Hand drift is0; maximum measured arm scale error
is0.0000008345. The cloth triangle minimum area ratio improves from0.2013 to
0.2215; no selected cloth triangles fall below10% of their rest area. These
measurements cover this walk, not every possible anatomical defect or action.

The new361-step native solve includes240 warmup steps. The121-frame saved
raw replay differs from the native samples by at most0.00000001491m. Compared
with the protected arm checkpoint, actor bones and equipped surfaces are exact.
The full walking replay has zero measured cape triangle intersections with the
arms, bracers, trousers, torso, belt, waist padding, skirt or neck/chest guard.
The lower helmet skirt still has up to40 triangle contacts at the sewn edge;
that seam remains disclosed. Surface tests do not certify containment or all
self-contact. Native movement is209.8mm, maximum per-frame step17.61mm and
unfiltered end/start gap3.34mm. No post-solve projection or loop closure is used.

Actual high-sample front/quarter/side/rear closeups were inspected. The earlier
shoulder tube/overlapping jacket is absent and the continuous sleeve is visible
through the elbow. The cape drapes behind it, with some small sharp folds at the
neckline. Complete walking reviews are still subject to the author's judgement;
numeric passes do not constitute approval or permission for export.

## Repeatable safeguards and reproduction

1. Inspect each actual visible garment layer before touching joints. A hidden
 donor sleeve is not proof that another native sleeve cannot overlap the cape.
2. Keep native limits and sealed fists; compare the saved complete action and
 the equipped mesh. Limits alone cannot detect garment collapse or bad skinning.
3. Isolate the cloth-only volume-preserving modifier from every vertex with any
 hand/finger influence. The full-cycle exact grasp comparison is mandatory.
4. Restore leg materials from their original DATA slots and UV atlas. Use a
 per-face material split for shared bracer/greave objects, not a whole-object tint.
5. Simulate against current equipped colliders and an explicitly assigned flat
 rest shape. Warmup clocks belong to the disposable simulation; reopen the
 protected actor before attaching its raw native replay.
6. Keep a single GIF palette for every frame. Check physical GIF palette blocks
 and every decoded frame; retain a pixel-exact RGB/APNG copy. Palette checks do
 not establish absence of render noise or z-fighting in other actions.

Run the recipes with `art/lord/animation_review/run_review.ps1`, separate fresh
absolute output folders and unique tags. Start from the immutable R24 source:
`restore_probe.py` -> its saved default scene -> `arm_setup.py` -> its saved
continuous-arm scene -> `cloth.py`. Run `actor_audit.py` on the continuous-arm
scene and `cloth_audit.py` / `render.py` on the final cape scene. Output folder
names containing `stills`, `loop_quarter` or `loop_side` select render modes.
`package.py` requires all60 frames from each loop, receipts and the two audits.
The native setup and raw sample archives remain in the external output tree.
Keep every failed/proposed receipt immutable when the author requests changes.
