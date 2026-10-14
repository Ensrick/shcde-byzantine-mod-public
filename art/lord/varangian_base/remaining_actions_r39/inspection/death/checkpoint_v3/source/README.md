# Current Lord death adaptation

Owner `/root/lord_inspection_r39`; this is a new subfolder. Root schedules native
jobs and owns shared ledgers, commits, cloth, production media and acceptance.
Inspection's exact current V6 actor and its pending contact/cloth review are
separate. No source scene, original action, rig/rest/weights/UV, model material,
fist, wrist limit, installed atlas or runtime change is authorized here.

The accepted source is `D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend`,
SHA `f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9`.
Its `Varangian_Danish_Forward_Fall_R4` spans 0–162 at 30 Hz. Existing-action
owner captured every half frame (325 poses), main body basis/evaluated matrices,
world/chest/two calibrated palms and actual mace. The NPZ is
`D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz`,
SHA `6a1a5d46a85d454c14797a11e41cc3d2e2c1dc0710177be4daeebb80b00dd62f`.
Do not duplicate its 115 MB metadata or the native scene.

`SKELETON_SOURCE_COMPARE.json` proves all 83 source/current main-body names,
rest matrices and parents, and the rig world matrix, are identical. This removes
the need to retarget the accepted body. It does not prove current armor behavior
or secondary-arm motion. The native job must compare actual saved body poses
with every accepted source sample rather than assuming basis equality is enough.
`MAIN_FIST_SOURCE_COMPARE.json` separately records original main digit controls.

Read the actual chronology in
`D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/DEATH_RELEASE_SOURCE.json`.
The original physics release is frame 19; the actual visible build remains held
through 24, blends 24–30, then is fully released. The left palm begins separating
earlier (first >5 mm at 22), so it must have its own intentional release contract.
A historical count of 31 held samples is not a release timestamp. Preserve
current `Lord_Mace` hand_r parent/inverse and key local transforms that cancel
the moving parent after deliberate release. A released grasp is explicitly
`not_required_released`, never a passing grip.

Next: prepare one complete source-guided body/secondary-arm/mace candidate.
Keep original current neutral fists, R26 source guard and R28 clavicle profile.
Before release fit both current chains to the common shaft with whole-chain
bounded changes; after release follow the source fall without forcing a grip.
Protect all original captured meshes/materials/actions/rest/constraints/bindings.
Check the whole equipped body and weapon against the floor and implicated armor,
and exact final body/mace holds at end+1, end+30 and end+120. Do not force a pose
through the chest to satisfy palms, adjust source anatomy limits, or call a
source cup-axis measurement an actual enclosed-grip certificate.

The original complete 5.4-second preview and eventual 28 native phases over
2.1 seconds are different artifacts. Native retiming and 4.725-second corpse
cloth hold need explicit later contracts. Current model floor-aware cape is a
fresh simulation; old walk/death cache cannot be reused. Production complete
multi-angle MP4s, endpoint hold and author review follow actual native guards.
No Blender launch before the root grants the exclusive slot and the matching
resource gate. Body-only jobs use the approved >=4 GiB startup / >=2 GiB live
reserve profile; physics/PBR retain >=5 GiB startup. Stop only the owned child.

## Current preparation, 2026-10-13

The complete V4 numerical arm/mace plan is at
`D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death/complete_plan_v4/PLAN.npz`,
SHA `6a63c829ee0d61417bbf69dea40b5437f9fd6676497c4a5fe8e2bd953328a541`.
All 325 original half phases are present. Original sealed anatomical limits,
neutral wrists and closed fingers stay intact. The full current relative grasp,
including radial and rotational offsets, is preserved through left release 21.
Only positions and complete upper/forearm directions guide released hands;
incompatible historical wrist rotations are no longer forced onto neutral fists.
The right hand holds through 24, the weapon transitions over 24–30, and its
original sampled world matrices are exact from 30. Original current mace parent
and inverse must be retained; local keys cancel that parent after release.

`WHOLE_PATH_CHECK.json` and `FK_PHASES.jsonl` record complete scalar checks.
Required held full-matrix error is at most 1.82e-6 against the unchanged native
2e-5 gate. Released controls move at most 2.499995 degrees per source half phase;
actual local joint rotation steps are at most 4.8296 degrees. This stricter
continuation temporarily differs from the source arm directions by up to 15.22
degrees during the fall. It is a source-guided current-arm adaptation, never
called exact historical arm/wrist fidelity. The old body source's nominal
132–162 held portion has small float32 reconstruction differences (basis at most
4.17e-7, evaluated pose 7.75e-7), mainly leaf digit controls; its bytes are not
identical. The adapted secondary controls are identical over that portion.

The bounded V1 solver stopped at phase 32.5 after 300 seconds and is retained.
Its expensive full old-palm rotations conflicted with the current neutral-wrist
model. Shared exact `batched_fk.py` plus a separate death residual removed the
repeated scalar evaluation overhead: independent residual checks cover every
phase and 1,300 bounded/initial vectors (maximum difference 7.28e-12 for V4).
The full V2 path exposed a 11.97-degree control change near a bound. V3 added a
stricter temporal continuation without relaxing anatomy; V4 tightened only the
held objective to leave a numerical margin before native readback. Every phase
now flushes its complete controls and desired weapon matrix so a bounded failure
does not discard the path. UTF-8 is explicit in all new durable documents.

`DEATH_BUILD_V1_FREEZE.json` remains a historical unrun 30 Hz recipe. The root
found that cloth expects integer frames at 60 Hz. See [CLOCK_V2.md](CLOCK_V2.md):
the new derivative must retime original complete body keys **and Bezier handles**
by two, leaving the source action untouched. Range 0–324 at 60 Hz preserves the
full 5.4 seconds. All 325 arm/weapon keys land on integers; all 649 native half
frames get critical geometry/guard checks. Held final checks become 325, 354
and 444. `retime_body_v2.py` is prepared; it has no native proof yet.

### Floor witness before correction

No native death actor has been built. `RIGID_FLOOR_DIAGNOSTIC_V1.json` transported
the exact captured current rigid surfaces through all 325 poses, and found
substantial intrusions below actual current Ground z=-0.004: helmet around
54 mm, current mace under the original matrix path around 55 mm, and right
bracer around 122 mm. This transport is a numerical diagnostic, not native skin
or constraint acceptance. It explicitly skips skinned armor, clothing and boots.
Equal mace endpoint length is not proof that old/current raw mace meshes match.

Earlier Varangian source construction applied outfit-dependent root lifts up to
47.3 mm and used the same -0.004 floor; those old checks did not cover the later
R9 Lord helmet/weapon/current bracers. `probe_accepted_floor_v1.py` is prepared to
record actual R9 Ground, source active actions/full clock, peak/final equipped
surfaces and floor triangles, plus raw mace geometry comparison. It has not run.

Next root-granted native slot: capture original-source and current-equipped floor
witnesses before correction. Then make the smallest declared action-specific
ground adaptation, with original model and local body motion preserved as far as
possible, and repeat full native/source/asset/floor/contact checks. Do not lower
the ground, silently lift the Lord, waive a contact based on equal counts, or
claim the old approval certifies the current outfit. New floor-aware derivatives
remain unaccepted candidates until full multi-angle review and author approval.

The first native original-source observer ran in exclusive root slot 25 as owned
PID 4208, exited 1 after 4.53 seconds on an empty evaluated optional mesh, and
saved no scene. The exact failure/runner/resource trace is retained under
`source_floor_probe_job25.*`; its old script and freeze remain unchanged. The
fresh `probe_accepted_floor_v2.py` flushes each object name, raw/evaluated counts,
render/camera flags and binding/modifier roles before geometry reductions.
Known empty legacy or body-cutout surfaces are preserved as explicit nonphysical
records, never a floor pass. Actual Ground/mace and a nonempty skinned/equipped
actor set are still required. The same lesson was applied prospectively to the
unrun current-model observer V3: disappearance of a source-nonempty component is
recorded as a quality issue, rather than crashing or silently excluding it.
Neither revised observer has run yet; the root grants their next exclusive slots.

### Complete floor evidence and new diagnostic actor preparation

The historical paragraphs above describe preparation at that time. The revised
original-source observer completed in G29, and the current equipped actor's
exact 649 native half frames completed as the immutable G30 prefix plus G42
tail. The merged witness is `current_floor_complete_v4/RESULT.json` in the
owned work folder. It proves source clock conversion and native source/fist
guards; it records substantial real floor intrusions, not a passing death.
The original R9 source also has floor crossings. Its prior motion approval
never certified this Lord's current equipment against the floor.

The measured correction remains action-only. A torso/chest/waist/leg-derived
Root Z envelope peaks at 23.67 mm and translates the **whole** equipped body;
it does not selectively move torso geometry. The original root X/Y, rotation
and scale stay unchanged. Coordinated negative-X postrotation at `neck_01`
and `Head` peaks at 9.97 degrees each. Released mace grounding is independent
world Z, peaking at 55.76 mm; original world X/Y/rotation/scale and the declared
split release remain protected. These are proposed corrections, not approvals.

The original pointwise arm correction stopped under its 300-second diagnostic
bound, retaining five sweeps and remaining floor failures. It was replaced by
one six-parameter whole-path offset curve with source-derived release ramps.
The ramps integrate unused native velocity budget and seal amplitude ranges
against every original pose's joint limits. The completed global fit keeps
the held prefix 0–48 exact and the original 2.5-degree-per-60-Hz control cap.
All 14 actual-source numerical arm surfaces clear the floor by approximately
1.20 mm over all 325 integer and 649 half-frame planning samples. This is
numerical planning evidence; native physical surfaces and contacts remain a
separate required check.

The ten skinned armor/underlay surfaces use captured original bindings and
weights, with a previously measured native calibration. The two glove clouds
come from the actual source's evaluated 2,272 original vertices. Their common
rigid transport follows the fixed neutral wrists/fingers and actual weighted
descendant chain; all held numerical glove floor minima matched the existing
native witness within 7.08 micrometres. No new weights, guessed finger geometry,
hand deformation or LBS substitute was introduced. Neither calibration proves
all future fitted contacts or author acceptance.

`build_death_v2.py` and `audit_death_v2.py` prepare a separate **unaccepted**
current-model actor. The complete old source's 802 body curves are copied and
exactly retimed with both Bezier handles by two. Only nine declared fields
change: Root location Z and the four quaternion components of each cervical
joint. The other 793 curves remain exact retimed copies. The current native
arm curve and parent-cancelling mace keys are separate actions. Original mesh,
weights, materials, joints, constraints, fists, wrist pose and all 188 actions
remain under the unchanged full canonical collector. The saved replay must
check all 649 actual half frames and final body/weapon/equipment holds at
325, 354 and 444; contact counts are observations requiring geometric and
multi-angle review, never seam exemptions.

Two concrete preflight lessons were applied before any native actor build:
held half-frame mace motion must use its actual hand mount, because native
Bezier body motion and Euler FK are not world LRS interpolation; and a saved
canonical signature must compare its exact JSON encoding because persistence
converts shape-key tuples to lists. The original collector and every protected
field remain unchanged. The full collector is retained because the proposed
streaming replacement has not completed native parity or been promoted.

No corrected actor or fresh death cloak has yet been produced at this entry.
The root must grant the next native slot. Full all-angle MP4 and author review
remain pending after saved native checks and a fresh action-specific cape bake.

### V3 critical physical domain before diagnostic save

V2 is frozen and remains unrun. The root required genuine hands and the entire
mace against the head/body at **every** corrected half frame, rather than only
the 15 disclosed armor-contact observation phases. The separate V3 builder
and saved replay now call `critical_surfaces_v3.py` for all 649 actual evaluated
phases. Both actual hand/finger regions contain 1,136 original vertices and
1,755 triangles per side; any positive actual hand/digit weight selects a
triangle, including transitions. The full mace has 7,766 vertices and 15,528
triangles. All 24 nonempty body, waist, leg, neck, head and helmet objects in
the original typed source are targets. No guessed palm/cuff or inherited
source-contact exemption is applied. Crossings and proved closed-volume
containment in either direction prevent saving even a diagnostic actor.

Several **original** physical meshes are open: the head, torso, legs, skirt
and some helmet pieces. Exact-coordinate edge and orientation checks establish
which actual components support a solid-volume interpretation. Open,
nonmanifold, degenerate, self-intersecting or ambiguous overlapping volumes
remain explicitly unsupported. They are never described as cleared. Exact
disjoint bounding boxes can prove separation without assuming volume closure.
Where closed components exist, the helper uses their actual solid-angle
membership and nearest-distance boundary test in both directions. Native
regression exercises this exact path, including self-overlap classification,
before production queries. Its native execution remains pending.

The helper's lazy BVHs skip expensive construction only after exact disjoint
bounds prove no intersection or containment. The independent reviewer inspected
the integration, source membership, hard-refusal paths, unsupported-status
handling and original guard preservation. No new concrete blocker was found.
The original source topology and timing receipts are in the owned work folder.
The latter measured 1.545 seconds for the conservative complete 25-surface
component-topology workload at source frame 240; it does not include native
BVH, winding, pose or file IO. Together with the measured 0.7-second native
floor scan per half frame, this motivates a separate 1,800-second finite
complete-job ceiling. Most disjoint geometry skips that worst-case work.

`DEATH_BUILD_V3_FREEZE.json` records exact inputs. No V3 native child or actor
has run yet; the root currently holds launches until capacity is available.
The first review movie will show the complete original **5.4-second** fall
plus a held corpse endpoint from three angles, initially body/equipment only.
The later 2.1-second native traversal and 4.725-second corpse cloth phase are
separate derivatives, not a hidden acceleration of this first review.
