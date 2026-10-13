# Lord R35 cloak and full carry-walk review

Current status: full native walk prototype available as four complete MP4s and
one four-angle video. Preservation/replay checks and actual240-frame visual
review are recorded. Neck/chest intersections and cloth loop seam remain
unfinished; no sprites or installation. See `PROPOSED_REVIEW.json`.
The author's request is in `BRIEF.json`.

## Protected source

Start from the R34 gold boot native recorded in `BRIEF.json`, SHA256
`5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4`.
Its body, donor armor, closed fists, rig, compact paired carry, purple cloth,
gold boot metal and original hidden garments remain unchanged. Do not restore
the older R25 actor just because its cloak once worked.

The sole new garment is one continuous29x37 sheet derived from the old hidden
R25 cloak, retaining its original UV and material. R35 fits its starting free
sheet behind the **current** armor and runs fresh native Blender Cloth. Only
the37 original neckline pins follow `spine_03`; no forearm or leg weighting.

## Input fit and limits

The old sheet intersects the current left scale armor. Frozen radial, rearward
and rearward/outward105mm trials failed before cloth simulation. Measured
source triangle footprints prove that the left shoulder needs at least151mm
posterior clearance. `fit_input_v6.py` moves only free input Y coordinates to
the posterior extent of actual armor triangles sharing each crossing's X/Z
footprint, with14mm clearance. Input-offset continuity is applied before
simulation. Original X/Z, pins, UV and topology remain exact.

The all-body rearY limit is only a safety cap; each target uses its own actual
X/Z crop, so rear boots do not inflate the shoulder. V6's maximum input change
is288.701mm. It clears free-sheet crossings but introduces new row0→1 neckline
strip contacts with torso/neck/helmet. These are disclosed in the independent
`input_fit_review/` receipts. They are not described as retained or clear.
Full native and actual multi-angle visual review must assess the final cloth;
an input crossing count cannot establish a functional cape.

## Native physics and portable replay

Use headless Blender4.4 through the checked runner on immutable R34 with
`build_cloth_v6.py`, new external output `walk_cloak_r35/native_v6`, and a unique
log tag. `NATIVE_DEPENDENCIES_V6.json` pins the direct imports before dispatch.
The recipe independently verifies the whole equipped actor's121 integer
phases before physics and copies its active action clocks only in the temporary
solver scene. All361 sewn-target keys are prepared before stepping Cloth.

Planned native solve:0..360 at60Hz,240 frames of warmup, quality20, mass.035,
structural stiffness18, bending.006, collision quality10,4mm cloth clearance,
2mm self clearance. Actual animated visible armor/body collision copies are
used. The tiny front-only helmet lip, eyes/brows, carried front mace and remote
ground are explicit exclusions. Gravity is on. Isolated wind is steady +Y,
strength30, with noise and flow0; old scene fields cannot affect it.
The measured flat rest key is explicitly assigned. The process ended without
its final save or error trace; the last intact checkpoint is301 actual samples
0..300. The complete selected **native120..240** cycle is retained exactly,
following120 simulated warmup frames. No missing samples are invented.

`recover_recorded_cycle.py` opens **exact R34**, then adds only
`Lord_R35_Native_Cape_Replay`, its private mesh/Key/action, original wool shader,
original UV and2mm Solidify. The121 native120..240 samples map to the unchanged
periodic actor's scene240..360 and are stored verbatim as linear one-hot keys.
No native frame projection, smoothing, fabricated loop
closure or actor keys. Save one compressed `.blend`, with save-version0.

The selected scene is `recovered_v1/Lord_R35_Cloaked_Walk.blend` under the
declared external R35 root. Its `build.json` records the exact mapping and
source/checkpoint/native hashes. The maximum end-to-start cloak gap is283.373mm,
so this is a **reviewable full-motion prototype, not an export-ready loop**.
The original360-step recipe and interrupted checkpoint remain immutable.

Native Cloth is baked into explicit portable mesh samples. Live re-simulation
requires running this frozen recipe from R34; the replay candidate itself does
not claim to contain a live persistent Cloth cache. Both raw samples and setup
are preserved beside the candidate.

## Review and storage

`audit_review/audit_saved_v2.py` pair-opens R34/candidate, protects original raw
state and extra bindings, samples the241 integer/half-integer actor phases,
compares all121 native cloak phases and120 linear halves, independently
regenerates sewn targets, checks the complete modifier/UV/material recipe and
measures all actual rendered2mm contacts. Numerical checks do not certify the
author's approval or universal anatomical/cloth quality.

The first audit completed paired-state protection, all241 original actor
phases, exact121 native/120 half replay phases and121 Solidify contact frames,
then timed out during its final postchecks. Its actual actor phase hashes were
not persisted; successful equality is supported by frozen-recipe control flow.
One separate continuation independently completed full post-state/inventory
checks and repeat replay, without repeating actor/contact collection. Eight
actual captured-snapshot refusal probes passed. The combined receipt explicitly
retains these boundaries. It rejects cloak quality: free-cloth torso/neck/body
crossings persist; no crossings were measured with arms/waist/skirt/legs at the
121 discrete integer contact samples. This is not continuous clearance proof.

Use `media_review/render_recovered.py` for the four checked render jobs only
after the saved candidate exists. Native240..358step2 gives60 frames at30fps,
the full2second current carry. The matching exact cloth simulation window is
120..238step2 (endpoint240 is audited but not duplicated in video).
`media_review/package_video_recovered.py` validates those render receipts.
Production lighting and scoped material tint
retain the original wool grain, bump, roughness and sheen. Global team tint
must be restored for this new cloak before the scoped preview tint runs, or
the older helper will flatten its shader. R33 purple/R34 gold slots are fixed.

The package retains four MP4s, five stills (including blue rear cloak), and
twelve decoded full-frame contact sheets. Root inspects every decoded frame
before recording `VISUAL_REVIEW.json`. Only then may the guarded cleanup remove
the exact240 owned PNG intermediates. Retain source natives, raw samples,
failures, recipes and receipts. Reuse the approved backup; no duplicate ZIP.

Actual delivery: `C:/Users/danjo/Downloads/Lord_Cloak_Walk_R35/` (Downloads
resolves to `D:/Downloads` on this machine). `all_angles_walk.mp4` has quarter
and side above rear-quarter and rear; each retains its original480x576 pixels.
Root inspected all240 decoded component frames and five stills, plus actual
overview first/middle/end layout. All60 overview frames were decoded and their
240 quadrants numerically compared with the inspected component videos.
`VISUAL_REVIEW.json` and `OVERVIEW_VISUAL_REVIEW.json` distinguish this from
desktop playback or author acceptance. Exact240 intermediate PNGs were then
pruned after complete hash/path validation, reclaiming82,223,311 bytes; all
primary videos/stills/sheets/native samples and failed evidence remain.

Original fifteen-minute render timeouts and preview-material cleanup failure
are documented in `RENDER_INCIDENT.json`. Separate `resume_render.py` and
`resume_render_v2.py` preserve215 inherited frames and render only25 missing.
Source/recipe/dependency/PNG metadata stay exact; observed rerender differences
are at most one8-bit level in1..9 channels, with a narrow64-channel limit and
exact alpha. No pixels are repaired. Cleanup now removes private OBJECT
references before restoring DATA links; fake-user inheritance was not observed.

The implemented `input_gate_review/` rejects V6's new upper-strip contacts.
`NEXT_CLOAK_FIX.md` is the concrete next correction, not a completed cape claim.

## Primary references and local evidence

Blender's [cloth shape settings](https://docs.blender.org/manual/id/4.4/physics/cloth/settings/shape.html),
[collision settings](https://docs.blender.org/manual/id/4.4/physics/cloth/settings/collisions.html)
and [cache documentation](https://docs.blender.org/manual/de/4.4/physics/cloth/settings/cache.html)
describe native pin/rest/collision/cache controls. These support the technique;
they do not prove our particular fit. Local evidence is the immutable input
diagnosis, exact raw simulation, reopened preservation audit and actual complete
multi-angle review. Parameter increases alone are not evidence of good cloth.
