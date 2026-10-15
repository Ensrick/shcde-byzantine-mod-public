# Reproducing the current Lord greeting preview

Proposed complete 3D preview; **author verdict pending**. The current R40 model,
original two-handed mace carry, approved materials and frames0..282 at60Hz are
preserved. Root/peer reviewed chronological images, not real-time playback. The
restrained greeting may read as attentive idle; native game timing, sprites,
export, runtime selection and installation remain open/false.

This section records the **actual completed route and its exact input identities**.
Its commands are reproduction instructions, not a request to launch jobs. All
recorded output directories already exist and must remain immutable. Never rerun
into them or delete bindings to force a fresh run. A reproduction needs fresh,
reviewed freezes/output paths and an exclusive root resource grant for each native
child. Newly generated freezes have new hashes; do not reuse historical hashes.

## Runtime, source and external data

The recorded Windows paths below are workstation bindings. Use the approved
Python3 environment with NumPy and the exact hash-bound Blender4.4/FFmpeg/FFprobe
binaries recorded in the freezes. The host Python path shown is present on this
workstation; the thin source archive does not install it or the native binaries.
Any relocation needs the documented path mapping and fresh review, not silent
replacement of hash-bound inputs.

```powershell
$Py = Join-Path $env:LOCALAPPDATA 'Programs/Python/Python313/python.exe'
$Repo = (git rev-parse --show-toplevel).Trim()
$Greeting = "$Repo/art/lord/varangian_base/remaining_actions_r39/greeting_r41"
$Work = 'D:/CodexArtWork/Lord_Greeting_R41'
$ActorArt = "$Greeting/actor_chunks_r47"
$ActorCase = "$Work/actor_chunks_r47_r1"
$ActorReceipt = "$ActorCase/aggregate_r1/ACTOR.json"
$ActorSha = '977119df1cab4f1868d12ae0ebdd00f7f09973c26d3df04e8f67777e8f6e1008'
$ClothCase = "$Work/cloth_r1"
$SolveFreeze = "$ClothCase/dispatch_solve/SOLVE_FREEZE.json"
$SolveSha = '592d8728ce0810f13f60d48e3631eff12fb147add8b0d8eccbe4c4d44a4e4a1d'
$Native = 'D:/CodexArtBackups/lord-varangian/greeting_r41/greeting_r41'
$AuditOut = "$ClothCase/saved_audit_r48_v1"
$ObserverFreeze = "$ClothCase/saved_audit_r48_v1_dispatch/FREEZE.json"
$ObserverSha = '3caa3a998c1c355c1cc35ca8c99d59d0c50a8e5db7c0906a73bcb08789478bf2'
```

Required appearance scene: `D:/CodexArtWork/Lord_Inspection_Cape_R40/arm_gold/build_r2/Lord_R40_Inspection_Arm_Gold.blend`,
SHA `dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06`.
The actual G83 saved actor is
`D:/CodexArtBackups/lord-varangian/greeting_r41/paired_actor_r1/Lord_R41_Greeting_Capeless.blend`,
SHA `03bb307c939d519e7c86ad53e0ffaeddaca6e5599d6db91d7cffb4a5997b2dad`.
G83 `paired_actor_r1/PROVISIONAL.json` is SHA
`9d42603e49bf93bc9b322346e1b32eee6239b1947e5ca1455132b6fbf6abf65d`;
its clean caller `paired_stage1_run_r1/COMPLETE.json` is SHA
`e04200462b571226db4be9f02645822b73a5e765dd14cc66e873650a252cb105`.

Quaternius UAL1 Standard `Idle_Talking_Loop` is CC0. The adaptation retains the
whole original0..88@30 donor, torso/head amplitude0.7 and28-frame recovery. Left
gesture amplitude is0: all six arm controls, fists and carry targets remain at
the actual source values. [R43 Stage1](actor_staged_r43/README.md) describes the
valid save/reopen construction route. Rebuilding Stage1 requires the original
donor, full source baseline/provenance, exact freeze and external dependencies;
it is not reconstructed from the thin recipe archive alone.

## 1. Current actor validation: fixed R47 mixed provenance

Follow [R47 README](actor_chunks_r47/README.md) and its original validators. The
current plan is `$ActorCase/PLAN.json`, SHA
`86a32d4c2698ef64e2c7511427feeb1e973f09f7eb79e00651348098d4e23151`.
It retains exactly seven original successes and performs seven new native jobs:

| Plan indices | Producer | Owned global phases | Retained identity |
|---|---|---|---|
|0..2|existing R45|0..299|Index1 is successful `chunk_01_retry_r2`, not a failed attempt|
|3..6|existing R46|300..399|Index3 is successful `chunk_03_retry_r2`, not a failed attempt|
|7..12|fresh R47|400..549|Six separate25-owned-phase jobs|
|13|fresh R47|550..564|One15-owned-phase job|

Each noninitial job freshly includes its preceding context. The completed result
is14 clean jobs,565 unique phases,578 actual evaluations and13 exact joins. It is
not one uninterrupted565-phase native writer. No failed physical witness is
reused. R47 only adds exact strict-disjoint confirmation for unresolved original
fewer-than-two-point BVH candidates; it changes no model, pose, holding exemption
or physical tolerance.

To prepare a new R47 case **when the exact retained banks are available**, replace
`$ActorCase` with a fresh directory before this command:

```powershell
& $Py -B "$ActorArt/prepare_chunks.py" `
  --existing-plan "$Work/actor_chunks_r46_r1/PLAN_RETRY_R2.json" `
  --existing-plan-sha256 '7d74950b070123b516b41b3558a8c68f8f6ffe41ae7bd0da04888296db507008' `
  --helper-sha256 'a47b6efe9bcee2028dc771fa54555a3ec9a8669042964914307121a813533750' `
  --root $ActorCase
```

Preparation verifies all seven retained CHUNK/resource receipts with their
original validators before creating new outputs. Their native/geometry banks,
source baselines and650-input R45/665-input R46 closures must exist and match.
New R47 maps bind684 inputs. This fixed mixed preparer does **not** bootstrap
fresh jobs0..6 when those original banks are missing. Rebuilding them requires
the original R45/R46 producers and a separately reviewed new provenance/plan
binding; do not fabricate retained receipts or change this fixed plan silently.

Run new indices7..13 one at a time only after review/exclusive grants and each
preceding clean closure. For each chosen index, take the exact member fields
from the reviewed new plan; its freeze hashes are not the historical plan hashes.

```powershell
$Index = 7  # repeat manually through13 only after each actual clean completion
$Member = (Get-Content -Raw -LiteralPath "$ActorCase/PLAN.json" | ConvertFrom-Json).chunks[$Index]
& $Py -B "$ActorArt/run_chunk.py" `
  --freeze $Member.freeze.path `
  --freeze-sha256 $Member.freeze.sha256 `
  --work $Member.resource_work `
  --resource-grant $RootExclusiveGrant
```

After14 actual clean successes, the recorded aggregate command is:

```powershell
& $Py -B "$ActorArt/aggregate.py" `
  --plan "$ActorCase/PLAN.json" `
  --plan-sha256 '86a32d4c2698ef64e2c7511427feeb1e973f09f7eb79e00651348098d4e23151' `
  --recipe-sha256 'd0058f2c8ca6dfec6e5616bfcb3f485f72ed4cdf58c41d78842b8f5858a07d4a' `
  --out "$ActorCase/aggregate_r1"
```

For a fresh case, supply its externally reviewed new plan SHA and fresh aggregate
output; do not use the recorded values above for different bytes. Actual aggregate
freeze SHA is `1742cd6af90def94bdbc965f040717226c15369561e771bdbdba5b32addcdd9f`;
its completed ACTOR is `$ActorSha`. The aggregate revalidates full surfaces,
topology, four-rig matrices/bases/actions, mace transform, contacts and all joins.

## 2. Fresh greeting cloth: prepare, then solve

See [cloth README](cloth/README.md). The actual parent freeze is
`$ClothCase/FREEZE.json`, SHA
`42b69bbcfbc3409582493d290ceeda34b327542bc305fce9e5c7da577f2ce05d`.
These commands record the actual sequence:

```powershell
& $Py -B "$Greeting/cloth/prepare_case.py" `
  --actor-receipt $ActorReceipt --actor-receipt-sha256 $ActorSha `
  --case-name cloth_r1
& $Py -B "$Greeting/cloth/dispatch.py" `
  --freeze "$ClothCase/FREEZE.json" --stage prepare `
  --resource-grant $PrepareExclusiveGrant
# Only after actual clean prepare closure:
& $Py -B "$Greeting/cloth/dispatch.py" `
  --freeze "$ClothCase/FREEZE.json" --stage solve `
  --resource-grant $SolveExclusiveGrant
```

`prepare_case.py` writes owned `cloth/ACTOR_BINDING.json` and `cloth/ACTOR.json`
and refuses existing bindings; its native output also uses the fixed greeting
`action_id`. Merely changing `--case-name` does not make an already-bound adapter
safe for a fresh full rebuild. Use a separately reviewed sibling adapter/output
mapping, preserving the exact model/pattern/profile/guards, rather than deleting
bindings, overwriting this successful case or relabeling a failed output.

The preserved garment has1,413 vertices/2,629 triangles, original UVs/eight
fastenings, bending0.012, self distance/rendered shell2mm, zero wind/noise/flow.
There are403 native steps:120 warm-up plus283 action samples. Actual native build
`$Native/RESULTS.json` SHA
`bf201e1debbc4c48fb7211a2bdd64b6a7809b0548230b2b543b0545def1bad66`
produced the caped scene SHA
`33a653e0f7a7cdc5f7f09f0e72eb700a66ffadb1def141708245525b967e81df`.
Do not substitute walk/inspection cloth samples.

## 3. R48 saved audit, then the final physics packet

Use the [R48 import-shim README](saved_audit_r48/README.md), not the original
`cloth/audit_dispatch.py` invocation. The first observer's import failure remains
failed/preserved as113bf78a; R48 loads the unchanged core dispatch explicitly.
It performs no model save or cloth solve.

```powershell
& $Py -B "$Greeting/saved_audit_r48/run_audit.py" `
  --recipe-sha256 'dfd52eebfcb85ae94a3578a17fdac8aa9856d25d2d15ca5364b384f219919191' `
  --solve-freeze $SolveFreeze --out $AuditOut `
  --resource-grant $AuditExclusiveGrant
```

The actual successful observer freeze is `$ObserverFreeze`/`$ObserverSha`.
`$AuditOut/RESULTS.json` SHA is
`04b34e4fb2130ffb501e2bd7b6a8399257d054fca610637ba9d0fea205f36617`;
its original-handle dispatch completion is native/caller0, SHA
`0d4a05df189a85d8eb9cbe91e467d5b9e9b0117f209ff951ce008c71e97eeddb`.
Use a fresh audit output for any newly reviewed observer run.

Only after actual prepare, solve and saved-audit completion, collect the packet
with explicit **current** actor/audit arguments (the old default actor_r1 path
is not the completed R47 authority):

```powershell
& $Py -B "$Greeting/cloth/write_cloth_packet.py" `
  --case $ClothCase --audit $AuditOut --actor-receipt $ActorReceipt `
  --out "$ClothCase/FINAL_PHYSICS_PACKET.json"
```

The writer SHA is `a34a7e03d36c625086ecace7646ae00a0a4fb506111d806c98b6e9fdb362279d`.
Actual packet SHA is
`e4eb99c1946b404c764a7fc67cfe250c0b169c9d6a2bbd7681d63adf205fe4f0`.
It binds565 half/integer replay samples,283 integer full-shell body/self phases
and zero sampled body/nonadjacent self crossings. Continuous, half-body,
coplanar and containment clearance is not certified.

## 4. Bind the actual R48 observer into fresh media banks

Use [R48 media binding](media_audit_binding_r48/README.md) around the unchanged
[media route](media/README.md). Calling only the original preparer omits the
successful R48 observer's orchestration closure. The wrapper SHA is
`12d2f0181b2e3d8a042520b92b0992013974d7d8e117d65a620cab80d58b756d`.
Actual bank label is `v1`; existing banks refuse overwrite. A new media-only
run needs a fresh label and newly approved bank freeze hashes.

```powershell
& $Py -B "$Greeting/media_audit_binding_r48/prepare_bank.py" `
  --build "$Native/RESULTS.json" `
  --build-sha256 'bf201e1debbc4c48fb7211a2bdd64b6a7809b0548230b2b543b0545def1bad66' `
  --audit "$AuditOut/RESULTS.json" `
  --audit-sha256 '04b34e4fb2130ffb501e2bd7b6a8399257d054fca610637ba9d0fea205f36617' `
  --solve-freeze $SolveFreeze --solve-freeze-sha256 $SolveSha `
  --material-proof 'D:/CodexArtWork/Lord_Inspection_Cape_R40/arm_gold/build_r2/MATERIAL_PATCH_PROOF.json' `
  --material-proof-sha256 'a295091fb3585c34644fef52fe247e23749b559d230a7095b865f21adea77940' `
  --actor-proof $ActorReceipt --actor-proof-sha256 $ActorSha `
  --observer-freeze $ObserverFreeze --observer-freeze-sha256 $ObserverSha `
  --bank-label v1
```

## 5. Three captures and packages, sequentially, then overview

Each capture requires its own exclusive grant and actual clean closure before
packaging/the next native child. These are the actual `v1` freeze identities:

```powershell
& $Py -B "$Greeting/media/run_capture.py" `
  --bank caped_greeting_front_quarter_v1 `
  --expected-freeze-sha256 'ef91b8494d9f919b632407449896acf38e5d462f1d1c059fb088d1425b715d64' `
  --resource-grant $FrontExclusiveGrant
& $Py -B "$Greeting/media/package_capture.py" --bank caped_greeting_front_quarter_v1
# Continue only after actual clean front native/caller completion and packaging:
& $Py -B "$Greeting/media/run_capture.py" `
  --bank caped_greeting_rear_quarter_v1 `
  --expected-freeze-sha256 '36dab2ff9413352a6a1493b1f042bf71ef35d2f1351f0cbb4ca11a5e72163b8e' `
  --resource-grant $RearExclusiveGrant
& $Py -B "$Greeting/media/package_capture.py" --bank caped_greeting_rear_quarter_v1
# Continue only after actual clean rear native/caller completion and packaging:
& $Py -B "$Greeting/media/run_capture.py" `
  --bank caped_greeting_right_side_v1 `
  --expected-freeze-sha256 '92144821f0b9fe2773de798d82f357d1802cea1a16b180d0e23a416ff7bddbf3' `
  --resource-grant $SideExclusiveGrant
& $Py -B "$Greeting/media/package_capture.py" --bank caped_greeting_right_side_v1
# After all three actual complete packages:
& $Py -B "$Greeting/media/package_overview.py" --bank-label v1
```

All three actual native/caller exits are0. Each view has142 unique PNG phases,
171 decoded frames at30fps/5.7s including30 endpoint-hold frames. Cameras,
480x576 panels, R40 EEVEE32 lighting and original materials remain. Combined
movie `D:/CodexArtWork/Lord_Greeting_R41/media/overview_v1/Lord_Greeting_Cloak_Three_Angles.mp4`
has SHA `84c2e3f95129f29b5ba5fb20a72057470f5ef1575332fb5416e9f3f8101c35e2`;
OVERVIEW SHA is `aa7384b4c7d9ffdfff48c60f94e57ef0c4eb84af28f04bb8745c0ccaba6c946c`.
`media/FINAL_REFS.json` binds the eight final report refs. Root visual receipt
45492ef6 and peer6e192b34 cover chronological images; neither claims real-time
playback, artistic approval or independent source certification.

## Source checkpoint boundary and resource rules

The137-source thin checkpoint manifest is
`source_checkpoint/actual_r48_v1/MANIFEST.json`, SHA
`616f6d14110442729996da13feb8520efd3a5b2855405b990854258e64ad441a`.
Actual recovery proof `a1dd67a8c1a341f200e5b19c65efa30b32cc57d96a454722686a59ce3480e4ce`
records exact restoration of255 payloads and three expected refusals. The255
payloads comprise137 application sources, four recovery tools,33 authority JSON
and81 report JSON. Actual source checkpoint commit is `6df8da2f7eb63757f3548b2c9b08142076d47846` (265 owned paths).
Fresh committed-blob proof is complete:
`D:/CodexArtWork/Lord_Greeting_R41/archive/final_selection_r47_known_r1/committed_readback_r48_v1/POSTCOMMIT_READBACK.json`,
SHA `0c505be73ebe81279a2cd6be85a8e897c8e1bb020e5da2ea8d52eda9e62e5ef6`. All265 committed paths match exactly
(261 archive files plus four root recovery tools). The committed-copy recovery
records255 exact payload restorations,163 exact CRLF files,122 syntax checks
and three expected refusals. It leaves the real index, repository config and
working archive unchanged; this reads the existing proof, not a new test. The
archive stores selected source and path/provenance metadata. **It is not a self-contained asset/build archive.**
It does not restore missing external actor/donor/approved-cape `.blend` files,
cloth pattern/raw `.npz`, native/geometry memmaps, full retained R45/R46 banks,
private baseline/provenance JSON, textures, installed executables or codec
binaries. Those bytes must be separately available and match the original
complete dependency maps. Do not manufacture external inputs from a manifest or
claim a clean fresh rebuild when they are missing.

Keep original retained process handles, CPU2/BelowNormal and guards: actor5GiB
entry/15s/startup300/live2/1200s per job; cloth6GiB/15s/300/live2/1500s child
with its existing work caps; media5.5GiB/15s/live2/600s child. Keep other chats
running and wait for memory. No auto-retry, process control, weakened anatomical
bounds, source/model changes or game installation is authorized by this guide.

## Repository-local Git long-path recovery

Windows Git staging refused an owned checkpoint path with `Filename too long`.
Root recorded the prior local value as unset and enabled only this repository
with `git config --local core.longpaths true`; actual local readback is `true`.
Evidence: `D:/CodexArtWork/Lord_Greeting_R41/git_longpaths/APPLIED.json`, SHA
`89aebbd9fdf87be7f3c839e63e0ec340d2bf18221cb0fb1301c02ddd63b30250`.
No global Git, game or desktop setting changed. If this local workaround must
be reverted, run the recorded rollback from this repository:

```powershell
git config --local --unset core.longpaths
```

This restores the prior unset local state; it does not remove files or shorten
paths, and later staging may again require long-path support. The change has
already been applied by root; these commands document it, not a request to
repeat or roll it back during checkpoint completion.

## Preserved earlier guide: source context and historical routes

The complete earlier guide follows **verbatim**, including its source/build
instructions and links. Its old current-status statements are historical:

- R43 Stage1 remains the valid saved/reopened provisional construction provenance.
  Original R43 full Stage2 has the native-versus-JSON signature defect.
- R44 shares that signature defect; preserve it for failure reproduction only.
- R45 fixes that validator and supplies the exact retained successes0..2. Earlier
  six-job/long-retry commands and descriptions of a running R45 route are
  historical, not the present full validation route. R46 supplies retained3..6;
  R47 is the completed mixed route above.
- The old `cloth/audit_dispatch.py` launch and unwrapped `media/prepare_bank.py`
  instructions are historical for this case; use the R48 wrappers above.

No valid old source instructions have been removed. Where its stale status or
launch recommendation conflicts with the current route above, use the current
bound receipts/commands above and the linked R47/R48 READMEs.

---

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
