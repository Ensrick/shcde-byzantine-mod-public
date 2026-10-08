# R65 mounted lance thrust — PROPOSED 3D review



Separate current-outfit action. R64 canter approval is recorded independently;

this round has no author approval, sprite export, installation or game claim.



## Motion source and adaptation



Kay Lousberg / KayKit `Knight.glb`, `1H_Melee_Attack_Stab`, CC0-1.0.

Local asset: `art/reference_workflow/sources/kaykit_adventurers_1_0/Knight.glb`,

SHA256 `60428e3abc09ba83e595d256e3af8c5c976b46cdae599f0802fc82b4a3445168`.

Licence and original source manifest are beside the asset. Source repository:

https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/tree/672074b73ba276876a19e8816ecdc5241817ab47



The original full 1.6-second action was sampled and rendered from two fixed

views, including windup and recovery. All 17 sampled body poses were inspected

in timestamped sequence sheets. It is stylized foot combat, not mounted lance

motion: use the measured shoulder/elbow/hand and chest trajectory as an explicit

adaptation, not direct action assignment. Its leg lunge is replaced by saddle

support, native horse idle, a supported torso lean and coupled shoulder/arm

travel. Do not claim that keeping a donor's pelvis frozen makes it mounted.



Primary contextual sources (not measured motion):

https://www.equusedu.com/interpreting-the-masters/mair/mair-plate-19 and

https://martialequestrian.com/weapons-and-tactics/ describe saddle support,

rider/horse coordination and mounted war-lance use. No footage pixels have been

auditioned from these pages; they do not certify the new action or its accuracy.



## Protected appearance and fitting



R43 current appearance is opened read-only at the sealed receipt hash. Its

original native right-arm controls keep their bounds; fists, fingers, body

meshes, UVs, materials and rest bones remain unchanged. The actual long lance

was hidden and attached to a turntable in that scene. This candidate attaches it

to the actual protected right-palm socket. Shaft placement uses the existing

mace's shaft grip station, never the wrist head as an assumed palm center.

The original mace stays hidden and bound for the legacy socket validator.

Additional lance binding, geometry and full-action contact checks are required.



Standing melee needs fresh cape physics and a verified plume fit on the new body motion.

Walking/canter cloth caches must not be pasted into this action. Early pose

probes are rigid cloth diagnostics, not finished review footage.



## Initial tooling failure



First solver invocation failed before its first key because Blender's bundled

Python has no SciPy. Log: `cat_r65_solve.log` / `.err` under

`art/varangian/_scratch/logs`. No source scene was saved or changed. The solver

now uses bounded NumPy Nelder–Mead, matching the established dependency-free

native-control method. Record the actual subsequent result; removing the import

alone is not an animation pass.



## Subsequent retained trials



`attempt_1/` preserves the first target/solver and five pose checks. The wrapper

then failed its final source hash assertion because its driver filename shadowed

the protected appearance scene path; the source file itself was unchanged. The

name collision was corrected and the same entry point completed in trial 2.

`attempt_2/` keeps that reach-oriented fit: it passed five listed pose contact

checks, but the shaft changed pitch too much through the thrust. Trial 3 gives

shaft alignment priority under the same native limits, without finger edits.



Trial 3's fresh cape was rejected by the unchanged preparation gate: maximum

edge ratio 1.711 and raw loop drift 60.738 mm. The worst edge was collar edge

0–15 at phase 25, from 75.13 to 128.51 mm. It is not approved cloth. Its captured

body inputs are preserved in the scratch `attempt_3/`; raw cape and plume caches

remain in `soft/` and `plume/`. Metrics and motion keys are in `attempt_3/` here.



Trial 4 retains every donor phase, allocates more time to the coupled drive, and

reduces the mounted torso-turn excursion. It does not alter rest bones, native

limits, fists or the cloth stretch gate. The donor's stylized pose locations are

soft reference targets: their reported fitting error is not a contact pass.

Actual native anatomy, binding and equipped geometry are checked separately.

Fresh trial-4 caches are isolated in `soft4/` and `plume4/`.



Trial 4 reduced collar strain and loop drift, but its maximum edge ratio 1.336

still failed the 1.25 gate. It stays in `attempt_4/`. Trial 5 reduces the mounted

turn to approximately ten degrees each way; supported forward lean, full arm

drive/recovery and every donor phase remain. The same soft physics and collision

buffers are retained; eight settling cycles are followed by explicit measured

loop fitting. Final native/render contact checks remain mandatory. Its fresh

caches are isolated in `soft5/` and `plume5/`.



Trial 5 still failed (max edge ratio 1.331, raw loop drift 98.410 mm), including

an early-rest collar failure. Reducing torso motion did not remove the cause.

Trial 6 reduced the rider collision padding to 10 mm; raw drift fell to 16.505

mm, but the maximum ratio remained 1.335 on edge 15–30 at phase 11. Neither is

accepted. `cloth_failure_probe6.json` and `collar_geometry_diagnosis.json` retain

the bounded investigation: the two points are only 8.32 / 5.98 mm outside the

actual rider surface, with strongly upward/lateral normals. An axis-aligned

rear field projects contacts along world +Y instead of those normals.



Trial 7 replaces only that rider/helmet collision response with nearest actual

3D surface/normal observations on the captured meshes. Nearest points/normals

are interpolated between the two surrounding captured phases; this is not

continuous exact collision certification. Barding collision fields, soft cloth,

gravity, wind, pinned roots, original rest lengths and acceptance limits remain.

The fresh cape is `soft7/`; the exact current-body `plume5/` solve is retained.

Rendered equipped contacts and a fresh saved-scene reopening are independent

checks, not substitutes for the author's visual verdict.



Trial 7 failed badly: nearest-normal response on the combined/open apparel

surfaces folded the cloak, with 2.488 maximum edge ratio and 657 mm raw drift.

It is retained under `attempt_7/` and `soft7/`, not the current solver. This probe

does not establish a reliable signed collision surface for layered clothing.



The subsequent R58 rigid physical-motion transfer passed length/root mapping,

but failed equipped clearance at every phase: cape/lamellar intersections,

some lance/cape crossings, and fresh-plume helmet contacts. It is not a usable

action. Its receipt and full preflight are preserved in `attempt_7/`. Neither

a low mapping error nor source approval certifies a new action transfer.



Trial 9 retained the original R55 supported combat start and shortened the

length of lance behind the unchanged palm grip. Fresh cape strain still failed

(maximum ratio 1.515); a larger-buffer fresh plume became noisy and failed

47/50 mm loop expectations (raw drift 58.727 mm). Neither cache is promoted.



Trial 10 used a closed convex torso-core hull and analytical native arm

capsules. It failed the unchanged cape strain limit (maximum 1.452). Its code

and metrics are in `attempt_10/`. Read-only comparison established that R55 and

R65 have identical initial cape coordinates and that vertices 0–14 really are

the wrapped shoulder seam, not an incorrectly ordered grid.



Trial 11 interleaves the existing collision projections with each distance

constraint iteration. The previous ordering corrected lengths first, then

projected collision points away from the body, immediately stretching collar

edges. This isolated solver changes that ordering only; original meshes, sewn

vertices, rest lengths, soft bending, gravity, wind and numerical gates remain.

Raw maximum edge ratio: 1.14645; pinned-root error: zero. The physical trajectory

is not an exact periodic orbit (47.082 mm raw drift). A bounded smoothstep closes

that drift during the final 0.45 s of recovery only; windup, contact and early

recovery remain untouched. The resulting length and root checks still pass.

Rendered geometry clearance and visual motion quality are independent gates.



Plume: retain the approved R58 physical ring trajectories with a rigid per-frame

helmet transform (`transfer_plume.py`). Helmet equivalence and root fitting are

under one micrometre. This is a motion transfer, not a new physics bake. The

source has inherited plume/dome contacts; `plume_baseline.py` reads the exact

approved scene, and `plume_equivalence.py` requires identical rendered geometry

and contact triangle identities at every integer phase. These contacts remain

explicit flags, never a claimed zero-contact result. Fractional poses are

checked separately after saving. No cape cache is transferred from R58.



This is a single complete thrust for 3D review. It is not yet synchronized to the

Knight carrier's two hit events; export/runtime timing remains a separate task.



## Reproduce



Run the repository's `art/varangian/gear/run_blender.ps1` with `inventory.py`

first (source inventory and complete donor audition), then `melee.py` with

`-ScriptArgs solve`. Outputs are isolated to this round and its D: scratch

directory. `probe`, `capture` and `review` require `keys.json`.

The source helpers in `mace_swing_r55/melee.py` supply seat following, native

controls and contact capture; its mace key poses are not used. No game launch.



## Completed review record



The complete 1.8-second windup, thrust and recovery is ready for author review:

`lance_right_r65.gif`, `lance_front_right_r65.gif`, `lance_arm_r65.gif`.

Each is 36 frames at 20 fps, covering the full 72-frame/40-fps source action.

All decoded timestamped frames and critical full-size grip/contact images were

inspected; no real-time playback observation is claimed.



`review_receipt.json` seals the exact scene and media. Full equipped preflight

checks cover 72 source phases. A separate process reopened the keyed scene:

73 integer and 72 half-frame probes pass the native joint/grip/lance/cape checks.

91 other mesh signatures and the original outfit materials/rest bones/fists

remain protected. The approved physical plume's inherited dome contacts match

exactly at integer phases; half contacts remain separately recorded flags.

The custom physical cape has an explicit bounded late-recovery loop correction.

Neither numerical checks nor source approval replace the author's new verdict.



Shown assembly: steel rider, Black horse, floral small-round shield and lance.

Other shields/coats/gold, carrier hit timing, all sprite facings, export and

installation are pending. Neighboring approved mace/walk/canter assets were

not changed. The saved helper's generic cape-only/fresh-motion property labels

are legacy metadata; this receipt defines the current complete action and the

plume transfer accurately. See `PROCESS_NOTES.md` for bounded repeatable lessons.

