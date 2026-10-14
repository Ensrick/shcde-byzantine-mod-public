# R39 mapping diagnosis: current neutral hands and old approved attacks

Owner `lord_remaining_review_r38`, 2026-10-13. This began as a read-only mapping
review and now includes separately frozen native observers. V8, V9, V10 and V12
ran only under root's serialized grants and refused before any arm keys or save.
The protected original model/source, human limits, game and desktop are unchanged.
Root owns tracking and action promotion. All trajectories here remain
**unpromoted diagnostics**; no complete current-model overhead movie exists yet.

## What is and is not broken

The original `existing_actions/arm_model.py` FK reproduces actual native current
palm positions to 0.001207 mm left and 0.000966 mm right. Full leaf matrix error
2.123e-6 is disclosed; it is not a palm-position failure. The 0.93 uniform arm
scale is already present in `armworld` and the chest attachment. It must not be
applied a second time as a supposed coordinate correction.

Both old and current palm channel z directions agree with the actual mace's
head-minus-butt geometry direction to approximately 1.23 degrees. Across all
three complete attack captures, old source discrepancies range 1.22903 to
1.23081 degrees; current carry is 1.23289 degrees. Thus there is no demonstrated
90/180-degree shaft convention error. Old cup radial distances from the actual
rigid shaft range 0.245 to 11.789 mm. These are source observations, not a perfect
source contact certification.

Main-rig worlds/rest hierarchy are already matched by the source owner. In the
captures, source clavicle motion is effectively constant: chest-local shoulder
head travel below 0.000628 mm and clavicle basis delta below 0.00936 degrees.
The adapter does not omit a large recorded clavicle translation. Current
inventory records identity-scale `Shared_Humanoid_Height`, current arm object
with only its original Armature modifier, and uniform arm-rig scale 0.93.
The source capture contains evaluated bones and prop worlds, **not a complete
old post-skin mesh survey**; no broader height-deformation equivalence is claimed.

The early target adapter changes axis by a fixed shortest entry-align rotation,
but translates source palm displacement without that rotation. This is an
explicit target-path adaptation, not one coherent rigid change of coordinate
frame. Rotating both point displacement and shaft direction consistently helps
some poses, but does not by itself produce a viable attack.

The large original coupled residuals also reflect solver/branch behavior:
bounded scipy TRF with three seeds improves even the unchanged legacy target.
The original clipped Gauss-Newton report therefore is not a proof that native
limits make the action impossible.

## Tested hard poses; original bounds unchanged

All values are offline FK residuals, not actual geometry or visual acceptance.
Neither old elbow locations nor a deformed wrist/fist is imposed.

| Pose / mapping | Right reference position | Reference shaft angle |
|---|---:|---:|
| Overhead45, legacy mapping / bounded TRF coupled | 43.124 mm | 10.257 degrees |
| Overhead45, coherent shortest map / bounded TRF coupled | 17.507 mm | 6.951 degrees |
| Sweep29.5, coherent shortest map / bounded TRF coupled | 50.789 mm | 18.161 degrees |
| Right-diagonal45, coherent shortest map / bounded TRF coupled | 81.699 mm | 3.544 degrees |

At the hard coupling weight, corresponding numerical two-hand closure is below
0.0022 mm and 0.0003 degrees. Closing a grip does not certify a good attack path.
The right-only comparison used five seeds: coherent mapping improves overhead
9.156 mm/17.325 degrees to 4.457 mm/9.075 degrees and diagonal
114.079 mm/15.199 degrees to 81.452 mm/4.234 degrees. Sweep remains roughly
18 mm/25 degrees. A full palm-frame roll alignment worsens sweep and is rejected
as a blind correction. Scaling trajectory displacement by0.93 is a separate
amplitude change, not a missing rig scale correction, and is not promoted.

## Neutral-hand geometry explains part of the remaining mismatch

The current fixed hand/forearm frame has a 73.328-degree channel-to-forearm
angle. The old evaluated frames vary: right 54–75 degrees in overhead/sweep,
up to83.923 degrees in diagonal; left approximately54–85 degrees. The original
`hand.matrix_basis` remains constant, so testing that field alone misses the old
evaluated wrist-frame change. The current neutral-hand invariant must remain
protected; copying the old elbow position and shaft frame together is not an
appropriate exact target for this rig.

For the actual current right geometry, upper-arm length is0.25111496 rig meters,
elbow-to-cup length0.33494701 rig meters and the cup-vector/channel angle
74.691648 degrees. These three quantities were checked under24 random bounded
poses; largest invariant error is below1e-6 in rig units.

An elbow position must lie on the upper-arm sphere, the elbow-to-cup sphere and
the neutral-cup channel plane. Solving their intersection gives zero or two
branches for each shoulder position. Across61 **unchanged** clavicle samples,
the coherent target has no even algebraic intersection at27/181 overhead
half-phases18–31,123/177 sweep half-phases9.5–70.5, and70/181 right-diagonal
half-phases. This is a necessary-condition diagnosis on a sampled clavicle
grid, not proof of continuous/global infeasibility or bounded shoulder/pronation
feasibility. Some shaft point/axis adaptation is required, not just an elbow
relocation or arbitrary guard expansion.

## Complete-path probes exposed remaining problems

V3 follows all181 overhead half-phases with the coherent mapping and bounded
TRF, using previous controls as a seed. It still changes a controller41.050
degrees in one sample; maximum source-path discrepancy148.596 mm/32.055 degrees.
This is rejected as an animation candidate.

Its idealized coupling also moves an entry control8.62 degrees to eliminate
small offsets that already exist in the accepted native grasp. V4 instead
calibrates the actual current right-to-left cup-relative matrix, preserves
radial and direction offsets, changes only its axial separation for sliding,
and reproduces native entry exactly. A stricter local2-degree/60Hz controller
step cap prevents branch jumps without widening source bounds. However, maximum
source-path discrepancy becomes204.693 mm/33.505 degrees, maximum grasp
residual reaches2.847 mm/3.832 degrees, and recovery ends on a different control
branch27.626 degrees away from original carry despite matching cup targets.
V4 is also rejected/unpromoted. Smooth controller numbers alone are insufficient.

## Next workable engineering step

Use a coherent source chest-frame mapping, the calibrated current grasp, and
the actual mace mount. Plan a reachable continuous shaft curve with the two
elbow-sphere/channel-cone branches; choose natural outward/down elbow branches,
not old exact elbow positions. Include tool roll and an explicit final native
carry orientation/control branch. The existing axis-only objective leaves roll
and recovery posture underconstrained. Carry the whole source trunk/hips/legs
unchanged into this adaptation, preserve neutral wrists/fists and the exact
source bounds, and reject unreachable targets rather than widen constraints.

These are implementation directions based on local failures, not a successful
completed solver. Every surviving numerical path still needs the native
pre-key guard, actual equipped mesh/grip/clearance, complete multi-angle pixels,
cloth, native playback sequence and author review before promotion.

## Reproducible private evidence

Private directory: `D:/CodexArtWork/Lord_Remaining_Actions_R39/mapping_review/`.
It contains `coupled_probe_v2.py`, `elbow_cone_v1.py`,
`full_overhead_v3.py`, `full_overhead_v4.py` and their named JSON receipts.
These recipes import the existing owner’s ArmModel read-only; they do not import
Blender. `RIGHT_MAPPING_TRF_V1.json` and both channel-angle JSONs retain the
earlier standalone numeric observations. Run with task-local
`OPENBLAS_NUM_THREADS=1` and Python3/scipy; do not reinterpret reruns as frozen
native-action evidence. Original source/sampling/early rejection records remain
unchanged in the source owner’s directories.

## Current overhead plan and actual geometry gate (R39, 2026-10-13)

V5's optimizer result was lost by an incorrect terminal validation against an
inset optimizer search box. The accepted source is inside its unchanged native
bounds; it is fractionally outside that search inset. `REACHABLE_V5_FAILURE.json`
retains the failed run. V6 checkpoints optimization before validation and uses
original native bounds for exact fixed entry/recovery. No anatomical bound was
widened. V3/V4/V5 are retained diagnostic history, never animation sources.

V6 plans the full current-rig overhead path globally with bounded cubic spline
controls, preserving the approved source whole-body motion and exact original
current carrying controls at both ends. The mace has its source-led independent
axial slide: its original location plus source fractional reach change times
the current original object-basis PCA shaft vector. Only location changes;
rotation, scale, geometry, parent and parent inverse remain original. This is
essential: the old attack moves its actual head reach from about0.435m to0.889m.
Holding the mace at one fixed point discards a major source prop action.

V7 only applies a tiny bounded grasp correction to that global V6 path. Over181
half-source phases, its calibrated two-hand equation residual is below0.000129mm
and0.000212degrees; maximum planned head displacement is0.0866mm and control
correction1.199degrees. Exact entry/recovery remains original. These equations
alone do not prove actual hand surface contact, native deformation or visual
quality. `AXIAL_SLIDE_CONTRACT.json` and `EQUATIONS_READBACK.json` pin the
independent affine derivation,40 rigid original finger-relative transforms and
neutral wrist frames. The source/current actual physical mace shafts are about
1.103522m, measured from actual mesh PCA endpoints rather than palm axes.

`check_actual_rigid_v7.py` now checks the actual current mace mesh against all
eight captured rigid helmet pieces and the solidified chest/neck guard over all
181 phases. It transports each helmet surface by the actual approved source
Head frame and the guard by spine03. It never uses a static helmet or a walking
body surface as overhead evidence. There are zero inclusive noncoplanar
triangle crossings in `ACTUAL_RIGID_SURFACES.json`. This is a sampled rigid
surface falsification gate; coplanar, containment, continuous motion and actual
skinned head/body/arm/glove geometry remain separate native requirements.

The new `build_overhead_v7.py` is staged behind `OVERHEAD_V7_FREEZE.json` and has
**not been launched**. It imports only the exact approved source body action,
checks every original key/handle and slot, and retimes complete key/handle tuples
to240..420 at60Hz. Every181 current native pose is guarded before new arm/prop
keys. The observer checks actual physical shaft rays at both calibrated palms,
finite shaft endpoints, native cup/plan agreement, original finger-relative
matrices, neutral wrists, unchanged limits and actual equipped contacts.

The accepted current source includes existing arm/body seam intersections.
The first native run is therefore an explicit diagnosis, not an expected actor
pass. It saves compact actual posed surfaces/matrices and exact triangle pairs
for localized source/candidate witness classification. Any unclassified arm/body
or weapon/equipment intersection prevents arm keys and candidate saving. Source
contact counts are facts, never blanket exemptions. Intentional hand/shaft
contact is limited to polygons whose vertices retain original hand/finger
weights; wrist/forearm transition polygons are not exempt. A surviving actor
still needs independent saved-file inspection, source-consistent cloth, at least
eight complete production review views and author approval before sprite export.

`freeze_overhead_v7.py` runs AST and pinned source/plan/dependency checks without
Blender. Python-only geometry predicates have analytic regressions, including
fail-closed empty selections. These test the checker, not the Lord's readiness.
Root owns the serialized native launch, shared tracking and promotion decisions.

`build_overhead_v8.py` is a separate frozen diagnostic derived from V7; the
original V7 recipe/receipt remain unchanged. Its only added operation is a
read-only source provenance capture at untouched frame240, before action edits.
`capture_native_provenance.py` records raw/evaluated triangle material/polygon
IDs, actual skin weights/group tables, existing source-index attributes and real
parent/root binding. It adds no mesh attributes. Identity mapping is only
asserted for a known topology-preserving ARMATURE/COLLISION stack with exact
actual topology/material agreement. Generated/masked surfaces remain unmapped.
The V8 package was launched and **failed** at source phase7.5 after15 completed
native observations0..7. The strict4e-6 mace/guide matrix check refused; its
violating matrix and partial posed arrays were not saved before the assertion.
`INCIDENT_V8_NATIVE_MATRIX.md` preserves that observability lesson. The source
file stayed unchanged and no arm keys or candidate native were written.

The separately frozen V9 observer retained the guide refusal and actual matrices,
but also **failed** at phase7.5 on the original4e-6 evaluated finger-relative
matrix criterion. It preserved16 matrix phases and15 posed mesh phases. The
raw source fist and anatomy guards passed. The worst finger-relative difference
was a4.0872e-6 translation matrix element; the actual local translation change
was4.45 micrometers, with polar rotation0.00000672degrees. Native-derived mace
affine error was substantially smaller than the FK guide error. These are
partial measurements, not a justified precision envelope or a complete action.
`INCIDENT_V9_NATIVE_PRECISION.md` separates observed facts from the still unproved
conditioning explanation and records the required native negative case.

V10 ran under G28 and refused after15 complete poses at7.5 on exact throat
triangle-array equality. Its actual one-degree changed-finger negative case
refused and restored the original raw pose. The separately frozen polygon-aware
V12 observer retains both original4e-6 comparisons RED and protects original
fists, neutral wrists, geometry, rest, weights, constraints, bounds and grasp.
No precision threshold or anatomical bound was widened.

## Current state after actual G41 and the clearance correction

The retained-Popen monitor actually closed G41 PID32332 cleanly after214.9s,
with minimum observed available RAM3.507GiB. Original source SHA stayed
`33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04`.
V12 captured78 actual phases0..38.5 before the hard physical gate refused49
mace-butt/waist crossings. Full partial surfaces/matrices are preserved locally;
no arm keys or native scene were saved. It also proved the actual7.5 throat
change is valid polygon-preserving tessellation, with both native triangle
captures and unchanged original polygon/material/source-index correspondence.
This resolves that observation defect, not the attack or its precision RED.

The waist's original linear skinning law matches78 actual native poses to
0.254micrometers maximum. Its full source-body predictor localizes butt contact
to38.5..49. A20mm axial-only attempt was rejected. Pointwise coupled attempts
were also rejected for residual contact and controller branch jumps. The
torso-frame forward vector points down during the crouch and requested an
unreachable shoulder-to-palm distance; it must not justify broader human limits.

V19 instead fits one smooth additive coupled controller curve over31..57 with
source horizontal-front/up targets, then performs only a tiny grasp projection.
The original whole body, source axial slide, original fists/neutral wrists and
native limits remain unchanged; controls outside that interval and at both
endpoints remain exact. Its complete181 offline waist and nine transported
rigid-equipment tests pass. Maximum grasp residual is0.000128mm/0.000140degrees;
additive controller step1.681degrees, total maximum3.915817degrees, equal to the
original path maximum. This is planning evidence, not a native actor or pixels.

`build_overhead_preview_v20.py` ran under G45 and is **overall resource-refused**
at its original600second wall cap. All181 hard actual pre-key observations were
completed and preserved; no keyed receipt or scene exists for G45. The narrowly
reviewed V21 key/save-only resume has not saved an actor: G48 refused before any
child after its300second sustained-memory window; G49's fresh R2 child18392
completed source proof and loaded the exact181 domain, then stopped safely at
93.24seconds when global available RAM fell to1.818GiB. No complete keyed
receipt or scene exists. It verifies the complete exact source/model/pose/geometry domain,
then requires fresh all181 actual keyed equality and a clean new resource result.
`INCIDENT_G45_WALL_RESUME.md` records the evidence and pre-freeze signature fix.
Root authorizes only an explicitly **UNACCEPTED motion draft**
after all181 original hard physical/anatomy checks, including actual hand/body
contact. Original matrix fidelity and armor attachment contacts remain disclosed
RED. Complete native pre-key geometry is saved before keys; all181 keyed actual
poses and equipped meshes must equal the measured pre-key geometry exactly
before the same measured contacts/rays can be reused. A separate compressed
UNACCEPTED scene may then be saved; it cannot feed cloth/export/promotion yet.
The strict original V12 observer and all failed versions remain unchanged.

Remaining: actual complete key/save resume, independent saved-file audit, localized
quality contact/precision review, at least eight complete current-model review
facings, fresh attack cloth and the author's approval before sprite export.

`CONTACT_CLASSIFICATION.md` specifies the localized source-to-candidate seam
review and complete native/movie/cape path. `baseline_attachment_witnesses_v1.py`
has collected exact actual source crossing face IDs/points in joint-local
coordinates for all13 current arm surfaces. Bracers, original hands and elbow
underlays have zero source body crossings; source shoulder and scale contacts
remain unclassified. They are not blanket exceptions. `contact_witness_geometry.py`
adds all finite noncoplanar edge/triangle endpoints and oriented plane offsets
for detailed face-pair review, with five analytic regressions. Its plane offsets
are not closed-volume signed penetration distances. These preparations support
the next actual native diagnostic, not a completed overhead action preview.
