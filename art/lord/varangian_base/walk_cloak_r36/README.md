# Lord R36 equipped cape correction

The author rejects the R35 neck fit. Exact approved R34 remains the body/carry
source. R35 videos/native/raw failures remain unchanged; the correction is a
new garment. No game, desktop, sprites or installation.

## Latest checkpoint

See [FIXED_NATIVE_RESULTS.md](FIXED_NATIVE_RESULTS.md) for the current finer
fixed-triangle native cape and finished saved-motion/contact/static evidence.
Its sampled body/equipment crossings are zero. Complete four-angle frame review
is recorded in [PROPOSED_REVIEW.json](PROPOSED_REVIEW.json); the author verdict,
shoulder drape and cloth loop reset remain open. The earlier recovered and dense18 trials below
are retained failure history, not the current export or an approved cape.

The current recipe is `build_native_bilinear_fixed.py`, pinned by
`BILINEAR_FIXED_NATIVE_V1_DEPENDENCIES.json`; fitted input preparation and the
measured diagonal correction are described in [BILINEAR_REVIEW.md](BILINEAR_REVIEW.md).
Its fresh media pipeline is [media_bilinear_fixed_v1](media_bilinear_fixed_v1/README.md).

## Original recovered trial

One continuous29x37 mantle follows the outside of the actual current equipped
armor, including a continuous upper strip and short front closure. Eight sewn
points attach only two tiny front patches and a short nape patch to `spine_03`.
Side shoulders are free. Initial fitted coordinates also define the shaped
3D rest state: actual edges have the same metric, without R35's mean-row
flattening and up to8.674-fold strip extension.

Input V1 localized15 tiny left-clasp contacts; V2 fits that tip forward10mm
with3mm neighboring blends. Exact complete2016-triangle contact check passes
all34 current equipped surfaces. This is a starting-pose check, not motion
acceptance. The old R35 upper failure and missing/invalid-input refusals remain
in the independent `attachment_review/` evidence.

Native Blender4.4 Cloth uses gravity, actual animated equipped collision copies,
low bending stiffness, consistent rest, sparse pins and steady no-noise headwind.
The mass setting is per vertex; .0025 gives2.6825kg aggregate vertex mass.
It is solver tuning, not a measurement of a real garment. Wind strength2 is
also a visual candidate, not proof of natural motion.

## Interrupted solve and exact recovery

The solver stopped before final save. Cause is unknown: no final error/exit
receipt survived. The actual checkpoint contains361 samples0..360, including
240 warmup frames and one complete240..360 walking cycle. Cycle seams decrease
from133mm to45mm to34.137mm. The12mm selection target was not met; the final
loop remains OPEN. No samples, smoothing or closure are invented.

`recover_recorded.py` opens exact R34, compares all121 original actor phases to
the actual persisted source hashes, and adds only the new exact raw cloth replay.
The compressed candidate is external `recovered_v1/Lord_R36_Cloaked_Walk.blend`.
Raw data, input, sewn targets, progress and interrupted recipe remain retained.
Only one new native scene; no duplicate ZIP.

## Reproduction and review

Run headless Blender with `--factory-startup`, source R34 and
`prepare_input_v2.py -- NEW_INPUT_PATH`. Run bundled Python
`check_input.py NEW_INPUT_PATH` before native dispatch. Freeze dependencies in
`NATIVE_DEPENDENCIES.json`; invoke `build_native.py -- INPUT_PATH NEW_NATIVE_PATH`.
Neither recipe overwrites an existing output. The original V1 recipes remain.

Current recovery uses the fixed recorded window; changing it requires a new
review case, not overwriting the existing receipt. Follow `media_review/` for
full walk MP4 and blue team-color still, then actual saved-file/full-motion
contact checks. Review all decoded phases and neck/shoulder views before an
author verdict. Numeric passes do not certify natural drape or seamless motion.

Primary technique references:
[Blender cloth shape/rest settings](https://docs.blender.org/manual/id/4.4/physics/cloth/settings/shape.html),
[collision settings](https://docs.blender.org/manual/id/4.4/physics/cloth/settings/collisions.html),
[per-vertex mass](https://docs.blender.org/api/4.0/bpy.types.ClothSettings.html#bpy.types.ClothSettings.mass).
These describe the controls; actual local evidence establishes this candidate.
