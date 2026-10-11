# R29: restore the Lord's skirt, preserve its leg movement

**Proposed native walk review; author verdict pending. No sprite export or game installation.**
This fixes the rejected R28 skirt, not every open Lord model/animation issue.
Read [failure review](FAILURE_REVIEW.md) and the new
[correction protocol](LORD_CHANGE_PROTOCOL.md) before modifying this source.

## Part-specific source authority

| Part | Source | Scope |
|---|---|---|
| Original full skirt shape, UV, materials and leg-following skin | R27 `candidate_v7/Lord_R27_Carry_Waist.blend`, commit `f6a817f0ba` | Restored independently; R27's visible waist overlap is not an approved fit |
| Tucked paired carry, original source-arm safeguards, current other equipment and body walk | R28 `fitted_v12/Lord_R28_Carry_Skirt.blend`, commit `a0d67a7eb8` | Held unchanged; tucked carry still awaits author approval; its skirt is explicitly rejected |
| Upper skirt attachment only | R29 `attachment_v1/Lord_R29_Attachment_Prototype.blend` | New proposal, no other action or garment certification |

These native files live under `C:/CodexArtBackups/lord-varangian/`.
Exact paths/hashes are in `PROPOSED_REVIEW.json`. Never choose authority by the
highest revision number or promote this as a complete approved Lord.

## Actual correction and protection

`restore.py` restores all 2,182 original skirt vertices, topology, UV, materials
and skin from R27 into a separate R28 carry scene. `attachment.py` then blends
only raw-height >0.80 m mounting weights toward the lumbar attachment, reaching
full attachment at 0.87 m. No coordinate, width, length, opening or scale change;
no cap on leg influence. All 1,192 lower-panel vertices retain original skin.

Saved-scene `audit.py` rejects the actual R28 shrinking and injected destructive
shrink/leg-weight-cap probes. It compares actual world-space lower-panel motion
with R27 at all 121 integer phases: maximum error **0.0 m**. Existing source-arm,
closed-fist, neutral-wrist and clavicle safeguards pass 241 half-frame phases.
Other tracked meshes/skins, bindings, rig poses, actions and materials match R28.
See the protocol for the signature's declared coverage limits.

This is a geometry-and-binding repair, not a new animation. The original body
walk is `Lord R23 compact paired carry walk`, native 240–360 at 60 Hz. Three
complete moving views use 240–358 at every second frame (60 frames, two seconds,
original speed); GIF durations 30/30/40 ms repeat to preserve that duration.

## Contact counts and visual limits

Read-only diagnostics sampled 13 phases. Original restored skirt/belt triangle
crossings peaked at 541; the upper-attachment prototype has zero belt crossings
in that sample. Padding and chest overlaps remain (peaks 244 and 167). These are
not automatically visible defects or proof of containment: layered mounting
geometry overlaps. Do not minimize them by shrinking the garment or suppressing
visible leg movement. Native frame sheets and moving previews decide whether a
visible edge escapes. Other actions need separate fitting review.

The native cape replays remain hidden and preserved because they were baked for
earlier fitting. A fresh equipped cloth solve follows accepted model fitting.
Do not claim the cape was repaired by this skirt change.

## Reproduce headlessly

Use repository `art/lord/animation_review/run_review.ps1`. Each `-Mode` is a fresh
absolute output directory; each `-Tag` must be unique. No desktop/game launch.

1. Run `restore.py` with the failed R28 scene and a fresh output folder. It opens
   and verifies the independent R27 source internally, then saves the restore.
2. Run `attachment.py` with that restored scene and a fresh output folder. It
   saves the weight-only prototype plus the precise allowed vertex list.
3. Run `audit.py` with the saved prototype and a fresh output folder. It reopens
   original R27, failed R28 and candidate in turn, verifies source hashes, and
   writes the immutable original-skirt authority snapshot and regression receipt.
4. Run `inspect.py` with the restore and prototype in separate fresh folders for
   actual binding inventories and four source/candidate phases from front/side.
5. Run `render.py` with the saved prototype and a fresh folder for four stills
   and three complete moving views. Inspect every frame, extremes and loop join.
6. `package.py` packages the selected recorded run into the new Downloads review
   folder. Its fixed selected paths are intentional: update to a new run rather
   than overwrite prior reviews. GIF decoding checks 60 frames/two seconds.
7. Freeze only after actual visual inspection; commit through
   `tools/git/rowcommit.py`, updating only owned Lord evidence rows.

Example (PowerShell, from repository root):

```powershell
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 `
  -Scene 'C:/CodexArtBackups/lord-varangian/skirt_restore_r29/attachment_v1/Lord_R29_Attachment_Prototype.blend' `
  -Script art/lord/varangian_base/skirt_restore_r29/audit.py `
  -Mode 'C:/CodexArtBackups/lord-varangian/skirt_restore_r29/audit_reproduction_01' `
  -Tag lord_r29_audit_reproduction_01
```

`evidence.py` provides strict NumPy-aware JSON serialization, including nonfinite
number rejection; run `test_evidence.py` with the bundled Python. Failed
`inspection_v1` serialization output and all rejected native scenes are retained.
`PROPOSED_REVIEW.json` pins this run's native evidence, recipes and dependencies.
