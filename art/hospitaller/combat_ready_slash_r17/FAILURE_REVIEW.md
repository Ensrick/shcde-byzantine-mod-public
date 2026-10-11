# R17 Tool And Candidate Failures

2026-10-10 self-review. ENGINEERING_REVIEW and FAILED_CHANGE_REVIEW reread.

The first donor render command targeted a private Temp directory. The workbench
refused it before Blender because reference output must be under
art/reference_workflow. Exact response: "Review outputs must be in a separate
directory under art/reference_workflow". No render, scene or game bytes changed.
Correction: separate owned art/reference_workflow/cases/hospitaller_r17_donor
output; preserve this refusal. This is an output-scope correction, not motion QA.

Read-only source inspection initially failed importing common_r17: Blender does
not add the script folder to sys.path. It failed before opening or mutating the
source. Added explicit local script path, consistent with existing unit scripts;
no guard or Blender dependency change. Exact traceback retained by this record.

First native donor observation then refused an assumed bone alias, neck instead
of actual neck_01. Original renderer inventory supplies all65 donor names;
corrected the explicit map from that inventory. No candidate was written.
Failed source_inspection folder retained; corrected output uses inspection_b.

body_a failed at Python parsing, before loading source: missing parentheses
around a multiline quaternion expression (line141). Exact body_a.log retained.
Correction adds expression parentheses and preflight py_compile before Blender.

body_b's exact protection rejected LeftForeArm during entry interpolation.
Slerp of an unchanged quaternion normalizes it and changes protected bits.
The failed builder and log are retained privately. Correction interpolates only
authored body bones, explicitly locks the original right wrist too, and retains
all finger/left-grip local values exactly. Added rejected-pose JSON/scene output.
Raw-key preservation is changed to the existing native bulk coordinate hashing
API to avoid converting millions of immutable cloth floats into Python lists;
all old raw keys/UVs/weights/shaders/images/bindings/curves/rest bones remain checked.

body_c stopped at the existing fixed-length leg solver: adult near-straight rest
plus donor upward pelvis shift exceeded ankle reach. Exact builder/log retained.
Correction adds a modest ready crouch and a minimal common pelvis height support
correction from both actual leg lengths/ankle goals. No limb scaling or relaxed
limits. Unreachable targets now preserve pose/goal JSON and scene before stopping.
Immutable source snapshot caching is bound to the actual source SHA; each new
candidate still receives a complete fresh snapshot comparison.

body_d reached the new supported guard but the mounted helper's lower-bone
direction-only alignment missed its own20-micrometre ankle bound by1.47um.
The recorded error was21.4677um with zero joint disconnection. Builder/log retained.
Correction explicitly carries the same anatomical hinge frame for BOTH leg
segments, consistent with the existing arm solver. The20um gate is unchanged.
Also make the final recovery frame use the exact saved guard instead of solving
a stationary ankle again, preventing a separate pole-guide seam.

body_e again refused leg reach in the initial guard. Reinspection identified
the deeper coordinate error: Hips.location uses the native rest/parent bone
frame, not armature-object XYZ. A proposed vertical crouch was partly sideways.
Preserved builder/log, then added actual native RED/GREEN pelvis displacement
reproduction before the next body trial. Correct every pelvis shift through the
actual rest/parent basis; lengths/ROM/20um gate unchanged. Cached metadata is also
canonicalized through JSON so tuple/list representation cannot cause a false
preservation mismatch. Numerical case records are not visual acceptance.

Actual pelvis RED/GREEN: old intended0.28m down moved0.28m backward; corrected
world displacement error0.000000211m. body_f then reached cut frame239 before
the unchanged native right-arm guard rejected165.74deg upper-arm axial roll.
Exact failed native scene, pose JSON, recipe and log retained. This is an actual
rig-profile incompatibility, not approval of donor-frame transfer. Correction
keeps the source-informed upper-arm direction/body motion but applies the
calibrated ready axial profile to its elbow plane. Original wrist/fingers and
all native limits remain fixed; contacts and complete pixels must decide fit.

body_g passed the pre-save pose check but native renders showed the sword near
the helmet instead of the fist. Read-only inspection found the actual source
sword socket matches approved R11 within0.51um; the source is not the cause.
The R16 props already have a CHILD_OF hand socket, added after the old world-key
authoring scripts. R17 duplicated that transform with new world keys. Actual
evaluated matrices drift by over1m from the intended hand-relative socket.
Failed G scene, renders, recipe and grip evidence remain retained. Correction
keeps the existing constraint and its rest basis constant, removing only the
new duplicate prop motion. Hidden alternate shield shapes are outside this
selected-Heater1 motion review and will no longer be rekeyed speculatively.
The regression tests actual evaluated matrices, not saved mount metadata alone.

body_h corrected the duplicated sockets but its saved half-frame check failed.
Actual read-only diagnostic found quaternions of opposite signs between adjacent
keys, reducing the interpolated magnitude to0.000014 and producing nearly180deg
leg flips. Integer poses alone miss this failure. Retain H scene, rendered
phases and complete diagnostic. Correction copies the new action and changes
only quaternion signs to the preceding hemisphere; original poses, geometry,
constraints and source actions are untouched. Exact integer matrix equivalence
and the same reopened half-frame test are required before native cloth.

body_i's sign-only repair exactly preserves all181 integer poses and removes
the near-zero quaternion interpolation. The same check still rejects45.35deg
right upper-arm changes at238.5 and253.5. Diagnostic isolates the blend, not
the wrist: relative source orientation passes180deg, while identity-slerp picks
opposite shortest arcs on either side. Partial-amplitude scaling therefore
jumps despite a smooth original clip. Correct source delta unwrapping against
the preceding orientation and scale the continuous axis/angle, rather than
reselecting the shortest arc. Actual original donor and saved native motion
are tested separately; neither is permission to weaken15deg or native ROM gates.

The generic unwrapped quaternion trial was NOT sufficient: original source test
still measured43.94deg changes. A collar-local anatomical direction trial also
failed40.93deg under uniform source-time sampling. Those first disposable tests
used Blender's24fps default import (keys0.8frames apart), unlike the actual
30fps native source scene; the corrected test explicitly imports at30fps.
The failed generic quaternion JSON and both failed logs are retained. The
uniform-direction JSON was superseded by the retimed rerun; that missing
intermediate report is not claimed as preserved evidence. The correction uses original source upper-arm
direction relative to its collar, mapped onto the ready native hinge's flexion
and abduction axes. Original source axial bone rolls are not transferred.
Motion-distance timing allocates more target samples to the fast source drive;
source order and complete46-frame chronology remain, target duration remains2s.
Actual30fps source regression: old axial/world blend129.80deg per target
half-frame; corrected anatomical/timed track4.436deg. Native body, equipment
and contacts still require their own checks; this source-only GREEN is not
native model approval.

body_j passes the half-frame speed/ROM/mount stages; the new endpoint test then
fails raw quaternion-dictionary equality. Actual reopened marker inspection
shows small quaternion magnitude differences, but world matrices match within
sub-micrometre precision, with all locations/scales unchanged. This is a
representation error in the new test, not proven physical recovery drift.
Use actual complete native world transforms at the four guard markers with
recorded2um precision; retain exact raw checks for protected fists/fingers.
The source, joint limits and native motion are not changed by this test fix.

J actual equipped-surface check then rejects shield/thigh contacts:28pairs at
guard/recovery;62pairs during early drive. All sword metal/body/helmet/shield/
glove and right forearm/torso checks in those eight phases are zero. Actual
triangle-weight attribution identifies LeftUpLeg/LeftLeg, not the supporting
hand. A controlled whole-left-upper-arm4deg outward turn clears all board/body
and board/helmet pairs in seven critical phases, while preserving the board's
hand socket and all fingers/forearm/wrist local poses. J scene/recipe/reports
are retained; promote only to a separate K candidate, requiring dense checks.

K's full35-phase equipped check rejects shield contacts at225..233 (up to86
pairs) despite the seven-pose audition. Run the same source through dense
supporting-arm trials; do not promote that sparse result as full clearance.
Foot observations also find0.0912 native-coordinate entry drift and sole z
down to-0.0691. An initial diagnostic incorrectly took the minimum of the full
vertex buffer rather than the selected-foot faces; corrected right/left region
observations reproduce the actual ground issue, with nonempty55/56-vertex masks.
Correction uses original planted ankle goals during entry/guard and preserves
the cut's actual ankle path, with the existing fixed-length coupled leg solver.
Native sole pitch/roll is maintained in world space while ankle local rotation
counteracts the moving leg, retaining source-relative yaw. No leg stretching,
protected toe/finger edits, body/root edits or new joint-limit exception.
# Dense shield and planted-foot correction results

The original 4-degree sparse support pass was insufficient: body_k contacts
peaked at86 triangle pairs between the audition poses. The preserved dense
audition (guard plus221..281 every2 frames) measures0/4/8 degrees at187/86/0
pairs respectively. Select8 degrees without changing the shield socket,
left forearm, wrist or fingers. Recheck the saved complete candidate.

body_l retains the source-supported step path, plants entry/guard ankles and
counterrotates the foot into native rest pitch/roll with source-relative yaw.
Observed entry ankle drift is1.19545e-5 native units, below the unchanged2e-5
target bound. The selected actual boot/sole triangles have minimum z7.67582e-8
over the sampled entry/cut, versus body_k drift0.091165 and sole z-0.06914.
These are native-coordinate observations, not calibrated human physical units.
The production builder now applies the same planted goals and yaw-only soles.

The fresh361-sample half-frame foot test on saved M fails the unchanged2e-5
entry-target bound: maximum drift1.87707e-4 at interpolation samples, with
all soles still above z0. The original sparse foot test missed the fractional
interpolation. Preserve M and its dense report. Add only half-frame planted
leg keys in a copied action; verify all181 integer native matrices remain
exact, then rerun the same strict dense test. No widening the bound, foot
scale, pelvis edits or reposing protected wrists/fingers. The cloth_a bake
began from M before this stricter diagnostic finished; retain it as a trial,
not the final candidate. Rebake from the corrected source.
## Cloth_a contact rejection

The M-based native trial completes and freezes301 actual mantle/cloak samples,
but its first8-phase contact observation finds mantle arm intersections during
the cut (right247/left108 triangle pairs at239), and cloak/body intersections
even at the initial frame (1013pairs). Sword/sheath contacts are zero at these
samples. Six-angle native phase sheet was actually opened; its early drive
also exposes a mantle/arm defect. This is not a cloth pass. Preserve the bake,
raw samples, report and rendered proof. Check raw versus post-surface stages
before changing settings. Original R16 sources and bodies remain protected.
Raw/post-stage diagnosis confirms real upstream contacts: cloak raw367 vs
post1013 at121; mantle raw201 vs post467 at239. The unsimulated source cape
already has399 body crossings. A one-direction backward rest-fit audition
still leaves128 after80 steps, so that trial is not promoted. Fit the new
copy's initial drape radially against actual resting body rays, checking real
triangle intersections with a bounded displacement. Keep all original shapes,
UVs, textures and bodies intact; this is a pre-simulation rest fit, never
per-frame/post-bake projection. Mantle's raw rest starts clear; reduce broad
rest support and restrict the sewn top band so the arms can lift the mantle,
with higher native cloth/contact quality. Require saved native contact checks
on the resulting separate trial, not an assumed parameter fix.
The first radial rest-fit preflight also rejects420-to240 remaining pairs,
maximum initial displacement0.72157. Its vertex rays miss limbs crossed only
by triangle interiors; therefore affected vertices whose rays miss receive
no correction. Add a bounded outward increment to every actually intersecting
face corner, retaining the maximum1-native-unit rest displacement cap and
zero-crossing requirement. This is a source-geometry preflight, not proof of
the subsequently baked cloth. The failed preflight log is retained.
The actual outward-increment audition reduces420-to56 pairs in24 iterations,
maximum0.91057 (still REJECTED). Increase only the convergence budget to32;
the same zero-contact requirement and maximum1 displacement remain. Print
the bounded history before any rejection. This does not loosen native body
limits or declare the subsequent simulation clear. cloth_b had already
loaded the first24-step/no-miss-increment helper; its recipe differs from
the current helper and must remain identified as a rejected trial.
At32 iterations the same bounded preflight reduces420-to10 pairs, maximum
0.99457, still REJECTED. Preserve its full printed history. Continue the
monotonically decreasing residual for at most40 iterations; retain zero
contacts and maximum1 displacement as refusal gates. If the bound or contact
gate fails, this rest fit is not promotable, regardless of near-convergence.
The exact production initial-fit preflight converges at34 iterations:420-to0
body pairs, maximum0.99457 within the unchanged1 bound. The40-step budget is a
cap, not all40 steps. Its full history and actual receipt are retained. The
obsolete cloth_b process was identified by its exact owned output path and
stopped (PID46428); no other Blender process was touched. Its partial cache
and native scene remain a rejected trial, never a completed bake. cloth_c
starts fresh from body_n and the passing initial-fit recipe. Final clearance
and appearance remain to be checked on actual native samples.
## Native absolute-key clock drift

Saved C freeze verification rejects exact index*10 timestamps. Actual Blender
absolute key times accumulate float error (30.0000019 at key3,3010.0078125 at
key301). Clock inspection records actual frozen vertex errors up to5.95e-5
at sampled visible poses. These tiny differences are not a native-arm limit
issue, but the newly requested freeze check must not be silently bypassed.
Keep C, raw samples, failed report/log and C renders. A new D candidate removes
only the two new R17 eval_time drivers and linearly keys eval_time to each
actual saved timestamp. No raw coordinates, body, source keys or materials
change; no rebake. Verify all301 raw keys exactly and actual integer/half-frame
coordinates with the original1e-5 geometric bound. Timestamp comparisons
account for observed float representation separately from geometric equality.
## C garment clearance remains rejected

C full original-asset/native-body audit passes, but cloth contacts remain:
mantle/body max886, right/left arms125/128; cloak/body1305, arms341/309.
Sword/sheath contacts remain0. Opened actual front/side cut frames expose
mantle/upper-arm clipping. Reduced pins and clearer rest geometry therefore
did not fix complete cloth. Keep C/D/raw/logs/native renders; no cloth pass.

Change approach rather than further pin/wind nudges: the existing cape adds
SMOOTH/SUBSURF after native collision, while the low-resolution cloth faces
can span narrow moving limbs. Test one subdivision on NEW garment copies
before native cloth, retaining interpolated source UVs and pin groups; remove
post-cloth smoothing/subdivision so the extra vertices participate in native
collisions. Fixed body/geometry/colours/limits remain untouched. This is a
structural hypothesis, not a proven cause or approved topology change.
Native quality12/contact12 on the denser copies; require actual saved
contacts and visual checks. E is a separate structural trial, not promotion.
Native E diagnostics separately confirm actual collision.use=True and enabled
modifiers on the body/equipment/closed skins. Missing deflection activation is
not demonstrated as the cause. Mantle's evaluated sewn attachment preserves
the initial world matrix within5.96e-8, before/after rest contact0: an attachment
offset is also not demonstrated.

However, E disk-cache file count fell from42 to6 after opening its live native
scene in another diagnostic process and disabling Cloth. This observation makes
the concurrently shared cache untrustworthy; opening a live-physics .blend is
not a guaranteed read-only operation on its disk cache. Stop only the owned E
baker, retain its partial scene/log/cache and diagnostics as invalidated trial.
F repeats the structural experiment with private in-memory ptcache, collects
actual samples and freezes them before any external saved-scene inspection.
No probe may open a native/live candidate while it is baking. Raw frozen NPZ,
keys and disabled-physics scene remain the delivery authority, not cache counts.

## F structural trial still fails garment clearance

F completes301 actual samples on5537 mantle/5265 cape vertices with private
memory cache. G copies the freeze and repairs only its timestamp clock. All301
raw keys per garment are exact; eight integer/fractional playback checks stay
below the unchanged1e-5 bound (mantle7.153e-7, cape4.530e-6). Live physics is
disabled. The G full original-asset/body audit passes361 native samples and36
equipment phases, but garment contacts still FAIL: mantle/body1727, arms272/256;
cape/body1922, arms832/461 maxima. Sword/sheath crossings stay0. Counts across
different topology are not a normalized severity comparison or proof of
improvement. Initial drape is clear against the body, but warmup-to121 already
has contacts, so the attack alone does not explain this defect.

Preserve F/G native scenes, raw NPZ, logs, reports and rendered review evidence.
No further blind pin/wind changes, no cloth-pass or author-approval claim. Test
frozen/native world attachment equivalence and initial collider contacts to
separate freeze/coordinate errors from the native simulation. The shared source
and approved appearance are unchanged. Guard endpoints have raw local cloth
deltas0.16865/0.77848; cloth-loop seams and the full action bank remain open.

## Reproduced sequential-setup mismatch

G freeze-world diagnostic confirms exact native/display matrices at eight phases
for both garments and identical first-frame world vertices. A copy/socket error
is not demonstrated. However, actual initial cape/body crossings are450,
despite the recorded preflight reporting0. Mantle initially crosses selected
shield handles/straps77/34/32 pairs. Initial cape also crosses shield/proxy
surfaces. This is actual geometry evidence, not an absent collision flag.

The sequential production recipe leaves the scene at301 after collecting the
mantle samples. It prepares/fits the cape and its inverse attachment in that
end pose, only resetting to1 immediately before the second bake. Its body-only
preflight therefore checks the wrong setup pose and omits hardware contacts.
Keep F/G as RED evidence. Narrow correction: explicitly set1 before EACH new
garment's copy/rest fit/attachment, assert that pose in the helper, and fit/check
against all actual collider surfaces. Preserve the original1-native-unit fit
cap and zero-crossing refusal. A setup-only production mode tests both garments
without a full bake. This correction is not yet a complete cloth pass; native
movement/contact and multi-angle review gates still apply.

The setup-only H test correctly refuses mantle143-to392 remaining pairs after40
iterations, maximum0.93444 within the unchanged1 displacement cap. Hardware
contacts clear but the radial fit moves those regions through the shield board
(376 board/16 studs pairs). Preserve H/log, do not start a bake. Local nearest
equipment-surface clearance replaces torso rays for equipment only; body/proxy
rays retain the existing method. Same40-iteration/1-displacement/zero-contact
refusal gates; test both actual start-pose garments again before baking.

Local equipment-clearance setup I also refuses mantle143-to564 pairs, maximum
0.48000. Its log and source checkpoints remain; neither H nor I starts a native
bake or becomes the presented clothed scene. This new all-collider rest fitter
is unready and must keep its refusal. G is retained as a frozen diagnostic/body
review, not a cloth correction. Review media must be tied to actual G rather
than the latest unbaked code. Body motion is reviewable; garment repair is open.

The owned rejected-G GPU rendering session emitted no PNG before termination;
its log remains. It was stopped by exact PID/command identity, no other job
touched. A separate CPU render uses the same saved G, native preset and samples,
without the device-initialization stage. No lighting/exposure or source change.

Installed Blender5.2 cycles/properties.py shows refresh_devices queries CUDA,
OPTIX, HIP, METAL and ONEAPI. The scoped R17 renderer now requests only OPTIX
through its native get_devices_for_type API; original R12 renderer/preferences
remain unchanged. A separate four-image G probe completes on RTX3080Ti,
CPU disabled, Cycles hoplite-b/12 samples/280x336, without the HIP warning.
It is device-activation evidence, not a full-motion or cloth pass. Full media
still requires its own actual render/decoded-frame checks and source hash.

Full OptiX-only G rendering advances through all six clothed neutral views at
native12 samples. The redundant owned CPU renderer is stopped by unique exact
output-path/command identity, partial frames/log retained. No source, engine,
lighting or image parameters changed; only the disposable compute device.
