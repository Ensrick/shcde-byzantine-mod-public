# Fire Siphoner: step and aim correction, 2026-10-03

Separate art candidate. The installed first assembly and the accepted final
model are protected. This directory does not change runtime routing or sprites.
Author review is pending.

## Authority and scope

Original: `../../finish_r1/fire_siphoner_final_art_r1.blend`, hash
`11969ba175f1a475566fc3b1b3c9852b703369d36603a88f59381430af7f6697`.
The complete body/prop/plume action registry is `../../finish_r1/final_receipt.json`.
The deployed first assembly is documented by `../../game_r1/install_receipt.json`.
Latest author direction supersedes the earlier small aim variations: correct the
left knee turning during entry, move the left foot before the right, and aim
visibly higher/lower. Appearance, original fingers, grips, unaffected actions,
weapon mesh, materials and death performances remain protected.

## Reference workflow used

Follow `../../../reference_workflow/RUNBOOK.md` and its current validation limits.
Discovery used `tools/animation.ps1 doctor`, `routes --unit fire_siphoner`, and
local clip searches. Untouched Quaternius UAL1 `Walk_Loop` was rendered with the
workbench and inspected as a six-phase, five-view sheet. It establishes natural
whole-leg stepping, not a two-handed gun stance or an equipment/grip match. This
is a local edit of the accepted complete action; no unrelated donor replacement
or raw KayKit retarget is inserted.

All nine encoded source frames, including the cycle join, were subsequently
decoded and inspected in five views as `Walk_Loop_all_frames_0/1/2.jpg`.
The case and donor render are under
`../../../reference_workflow/cases/fire-siphoner-step-aim-20261003/`.

## Diagnosis and operation

The source already stages the left foot first, then the right. However, both
knee directions blend with the global torso phase: the right knee turns while
its foot is still planted, and the left knee keeps turning after landing.
The source observations are in `source_lower_chain.json`.

`build.py` fits each entire thigh/calf/foot chain, with an explicit bend plane
and calibrated axial frames. Each knee/foot orientation shares that foot's step
phase. The accepted actual ankle trajectories, pelvis weight shift, torso,
head, arms and paired prop are preserved. The initial attempt to advance the
left landing without moving the pelvis exceeded reach and was discarded;
timing alone is not a substitute for checking full-chain reach.

Wider aim holds and their complete entry/recovery joins rotate the device around
its real grips and refit both complete arm chains. They retain the original
20-degree static-pose wrist diagnostic cap, original fingers and actual surface
clearance tests. These are pose-specific safeguards, not universal anatomical
limits. The candidate aims 18 degrees above/below middle; the previous variations
were 6 degrees. The fire stream remains separate from the mesh.

Plume reuse depends on unchanged head/torso movement and source timing. No new
cloth simulation is claimed. Changed-arm proximity still needs pixel review;
bone/frame checks do not certify physics clearance.

## Reproduce and verify

From repository root, run headlessly:

```powershell
& ./art/fire_siphoner/run_blender.ps1 -Blend art/fire_siphoner/finish_r1/fire_siphoner_final_art_r1.blend -Script art/fire_siphoner/firing_candidate/r2/probe.py -Tag fs_firing_r2_probe
& ./art/fire_siphoner/run_blender.ps1 -Blend art/fire_siphoner/finish_r1/fire_siphoner_final_art_r1.blend -Script art/fire_siphoner/firing_candidate/r2/build.py -Tag fs_firing_r2_build
& ./art/fire_siphoner/run_blender.ps1 -Blend art/fire_siphoner/firing_candidate/r2/fire_siphoner_firing_r2.blend -Script art/fire_siphoner/firing_candidate/r2/validate.py -Tag fs_firing_r2_validate
& ./tools/animation.ps1 preserve --source art/fire_siphoner/finish_r1/fire_siphoner_final_art_r1.blend --candidate art/fire_siphoner/firing_candidate/r2/fire_siphoner_firing_r2.blend --armature Shared_Humanoid_CC0_Rig --report art/reference_workflow/cases/fire-siphoner-step-aim-20261003/preservation.json
& ./art/fire_siphoner/run_blender.ps1 -Blend art/fire_siphoner/finish_r1/fire_siphoner_final_art_r1.blend -Script art/fire_siphoner/firing_candidate/r2/render.py -Tag fs_firing_r2_before -ScriptArgs original
& ./art/fire_siphoner/run_blender.ps1 -Blend art/fire_siphoner/firing_candidate/r2/fire_siphoner_firing_r2.blend -Script art/fire_siphoner/firing_candidate/r2/render.py -Tag fs_firing_r2_after
```

Redirect each runner's output to a scoped log. The workbench preservation report
must be a fresh path if rerunning. Run `media.py` with bundled Python after renders.
It only lays out genuine rendered frames; it does not paint or generate them.

The review uses actual production Cycles lighting and shader appearance with
red team color, 12 samples, fixed five-view cameras, 20-fps playback and both
entry and recovery. Review all sampled phases, boots/knees, wrists, grips,
weapon/body clearance and plume. `validation.json` records half-frame motion,
real palm sockets, actual boot soles, original-pose comparisons and join checks;
surface collision tests run every four integer frames. Independent preservation
has its own documented coverage/exclusions. Numerical passes are not visual
approval. The candidate registry is `receipt.json`; the original registry is
unchanged.

Final saved-file diagnostics: 1,072 half-frame samples, maximum palm/handle error
0.307 mm, unchanged original finger transforms, 148 sampled device/body surface
checks with no reported overlap, and 128 fresh plume/arm/weapon bound checks
with minimum separation 87.39 mm. Full action/hold joins match within Blender's
quaternion precision. The source boot sole penetration (-6.688 mm) is inherited;
the correction changes measured soles by at most 0.072 mm. These diagnostics do
not replace visual review or the author's verdict. All 453 source actions are
preserved. `checks_summary.json` and `case_review.json` retain compact evidence;
the detailed local reports and rendered pixels are regenerated outputs.

Review framing also matters: 123 initial side-view frames/holds cropped or
touched the canvas because of the long nozzle. Side views now use a wider
aspect ratio (400x340 motion, 480x440 holds), preserving camera direction,
orthographic scale and character pixel height. Front/rear/quarter projections
and the matched quarter knee comparison are unchanged. `media.py` now checks
every candidate PNG's alpha envelope with a three-pixel margin before producing
the deliverable GIFs/sheets. This is a framing check, not an animation certificate.
Inspect extreme hold poses with new cameras before a long review render.

## Next after review

Only following the current author review gate: make a new frozen export adapter,
rebuild/recheck the changed banks and exact nozzle tracks, then stage/install a
scoped package. The existing atlas continues to use the old motion. Its native
fire cycle starts from ready, whereas the longer rest-to-aim action here is also
reviewed. Runtime rest/ready transitions need explicit integration, not an
assumption that merely exporting a private bank makes it play in-game.
