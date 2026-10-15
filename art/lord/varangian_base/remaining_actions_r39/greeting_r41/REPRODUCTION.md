# Reproducing the Lord greeting preview

**Superseded Stage2 instructions:** The original R43 full Stage2 and R44 chunk
route share the native-versus-JSON signature defect described in
[G88 signature failure](G88_SIGNATURE_FAILURE.md). Current validation uses the
reviewed [R45 route](actor_chunks_r45/README.md), which is running and has not yet
been accepted. Older Stage2 commands below remain historical failure-reproduction
instructions, not a recommendation to launch that failed baseline.

This is a current-model 3D review pipeline. It does not export sprites, replace
native animations, install files, or establish author approval. Use the final
current manifest and review receipt for the actual completed artifacts; an
intermediate file named `PROVISIONAL` is deliberately incomplete.

## Appearance and motion are separate inputs

Keep the approved R40 capeless actor `dd831b45…3005d06` as the model input and
the equipped R40 inspection as the appearance reference. Preserve meshes, UVs,
weights, original materials, fists, wrists, constraints, rig rest transforms
and equipment bindings. Never return to the older actor to recover an action.
The original-map-preserving R40 worn-gold arm material remains part of this
appearance. Do not substitute a new flat gold shader.

The motion source is Quaternius UAL1 Standard `Idle_Talking_Loop`, CC0, donor
hash `69591853…ed67997`. Its complete original 0–88 range at 30 Hz was inspected
in three views. The review adaptation is 0–282 at 60 Hz: torso/head amplitude
0.7, with a 28-frame return. The current greeting retains the original paired
mace carry throughout. All six original native arm controls, left cup, axis
and elbow targets stay constant; body and head follow the constrained source
adaptation. This is a restrained address/nod, not a free-hand wave.

The discarded free-hand attempt is described in `G82_CONTACT_FAILURE.md`.
Its lower-finger contact was real. Do not expand holding calibration or alter
the hand model to make that rejected path pass.

## Build and validate in bounded stages

Run Blender headlessly through the owned-process callers. Each new freeze
names exact source/dependency hashes, fresh output paths and an exclusive root
resource grant. Keep the original process handle, two CPUs, BelowNormal
priority and memory/time limits. Never replace a failed receipt with a clean
label or control another chat's native process.

1. `actor_staged_r43/run_stage1.py` builds the source-led motion and writes the
   two new actions. Its 283 fitted observations preserve the protected source,
   exact carry endpoints and timing. It saves and actually reopens the
   candidate, comparing full static/action signatures. Its only success output
   is `PROVISIONAL.json`; it makes no complete-contact or cloak claim.
2. Inspect the eight-pose, three-angle diagnostic using
   `assigned_pose_probe_paired_r43`. The renderer reconstructs the captured
   poses on the original actor in disposable memory and verifies all 13
   recorded surfaces and complete joint matrices. These are selected poses,
   not playback or complete clearance proof.
3. `actor_staged_r43/run_stage2.py` opens that exact saved candidate. It binds
   the exact Stage1 freeze, receipt, candidate and clean process completion;
   another job's clean exit cannot substitute. It freshly samples all 565
   integer/half-frame phases and runs the original hard contact, fist, joint,
   planted-foot, held-mace and temporal checks. It performs no refit, new keys
   or save. Full zero-failure coverage and final signature equality are needed
   before `ACTOR.json` can feed the cloak pipeline.

See the staged folder's README for the actual caller arguments. Give path
arguments with their actual hashes. Do not select inputs by modification time.
The guard is specific to this rig and sampled domain; it is not a universal
human-anatomy or continuous collision guarantee.

## Fresh cloak, then full video

Use `cloth/prepare_case.py` with the completed actor receipt, then its separate
prepare, solve and saved-audit dispatches. The original 1,413-vertex planar
garment, UVs, eight fastenings and approved quiet-standing profile remain.
Bending is 0.012; the actual render shell and self distance are 2 mm. Wind,
noise and flow are zero for this standing action. Never reuse inspection or
walking cloth samples, add corrective filtering, or silently remove the shell.

For this clock, 120 warm-up steps plus 283 action samples give 403 genuine
native cloth steps. Saved integer body/self-contact and raw integer/half replay
are separate checks. Run `write_cloth_packet.py` only after the actual solve
and saved-audit callers close successfully. Their technical passes still
require complete visual review and the author's verdict.

The `media` adapter binds the final actor, solve, saved audit, source materials
and all four actual rigs. Keep R40 cameras, lights, framing and original PBR
maps. Capture front-quarter, rear-quarter and right-side views sequentially.
The review clock gives 142 original PNGs per view and 171 encoded frames at
30 fps, including the declared final hold; it adds no synthetic motion.
Package only after actual native/caller exit zero. Inspect the complete
chronological sequence and selected original-size frames, then show the MP4.

## Preserve a usable source checkpoint

Freeze inputs before execution, keep failed evidence immutable, and distinguish
construction, complete validation, fresh physics, pixels and author approval.
Capture the actual final actor/cloth/all-view dependency maps with the source
checkpoint tools. Use explicit selected small receipts, reversible private-path
bindings, byte-exact restoration checks and the scoped Git commit helper.
Native assets and intermediate frame banks stay in the owned work/backup area;
do not fill Downloads or Git with duplicate scenes, GIFs and render frames.
