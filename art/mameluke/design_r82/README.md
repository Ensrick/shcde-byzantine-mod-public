# R82: walking rear barding candidate

Author "Good, next?" accepts the shown R81 lance walking motion. It does not
waive the rear armor/leg failure that was disclosed with that WIP preview.
The exact R81 motion approval and hashes are recorded beside that source.

## Correction contract

Use separate front/rear walking garments and their sewn lower trim, preserving the
entire R81 horse/rider action, original meshes, materials, UVs, fingers,
equipment and gait timing. Keep originals hidden and unmodified so rollback is
simply reopening R81. No other unit, runtime, export or game changes.

R81 raw idle rear panel intersects the actual hind-leg surfaces in all65 tested
whole/half phases. The original relaxed R74 source has zero crossings with the
same selector. Existing raw skin-only repairs failed and remain frozen in R81.
R81's narrative notes incorrectly said the front panel passed: its unchanged
contact receipt also records front intersections at phases8/24 and neighboring
samples. R82's rear-only result preserves those exact front counts.
`rear_only_failure/` records that discrepancy; the scope then expanded to the
front garment. Its first candidate left raw R15 hems on the displaced front
panel, and that actual hem clipped (`front_trim_failure/`). `finish_trim.py`
hides those dependent trims and retains the native sewn front edge loop.
The first multi-angle proof then caught a front trim material mismatch: hidden
legacy R10 leather differed from the current visible R15 gold edge. The audit
and failed proof are frozen in `front_trim_visual_failure/`.
`correct_trim_material.py` changes only that derived edge's object material
slot, reusing the original gold shader. All4 displayed garment surfaces are
compared at65 poses before/after/save-reopen; identical geometry permits the
recorded passing contact samples to remain evidence, with that reuse disclosed.
No shader network or original mesh is edited. The corrected native is R82d.

## Diagnose before reuse

`diagnose.py` compares actual evaluated horses at all33 phases. The R59 fitted
cloth donor has a different registered hind-leg gait: up to62.55mm difference,
with identical object transforms. Its Body/Torso/Torso2/Torso3/Back carrier is
the same; `transfer.py` additionally checks that carrier at all65 whole/half
phases. The old20micron WHOLE-horse equality test remains FAILED, not relaxed.

This is a separate fitted display garment candidate, not a claim of identical
whole assemblies. It reuses the native walking cloth baked in the shared R59
recipe with the Mameluke's original rear armor/trim materials. It does not rerun
or claim a new physics simulation. Original R59 approval is not inferred.

The candidate must independently pass the same real target-leg crossings that
fail on R81, including its lower edge trim. The target horse gait is never
changed to fit the garment. All original Mameluke meshes, materials and actions
are fingerprinted before/after the change and after save/reopen. Both complete
armature world poses are compared at65 samples before save.

## Reproduction, headless only

From the private repository, bundled Python runs `start.py` once, then headless
Blender runs `diagnose.py`, `transfer.py`, then `check.py` (rear-only failure),
`front.py`, `check.py` (raw dependent-trim failure), `finish_trim.py`, `check.py`,
`proof.py`, `trim_audit.py`, `correct_trim_material.py`, then `proof_final.py`.
Inspect the
fixed-camera before/after proof before the full action. Python
`prepare_media.py` produces exact derivatives of the frozen R81 render/compose
recipes; headless Blender `render.py` makes the native Cycles bank and Python
`compose.py` makes the complete native-speed three-view GIF and phase sheets.
Run dependent steps only after the previous gate passes.

Actual receipts, not this intended sequence, establish which stages completed.
Sampling is not continuous collision/containment proof. Author visual approval,
other model variants, sprites and in-game behavior remain separate.

Human-authored horse source: owned Quaternius Ultimate Animated Animal Pack,
CC0-1.0, recorded in shared `art/horse/SOURCES.md`. Horse_Walk is the project's
registered derivative of that source. Existing R74/R81 appearances and R59
cloth are preservation/reference checkpoints, not universal quality proof.

Open next: saber walking/carry coverage; all appearance/horse/loadout/team-color
combinations in the eight-facing local gallery; the Mameluke-specific mounted
bow lower/upper layer and independently timed horse/aim audit recorded in R81.
No game integration until those requested reviews are finished.
