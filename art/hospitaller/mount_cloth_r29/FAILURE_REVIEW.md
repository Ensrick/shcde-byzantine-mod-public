# Mounting Cloth Investigation

Self-review: Sol (ChatGPT Codex), 2026-10-07. X-ORDERS-01 remains open.
This is not an independent technical review or runtime incident/deployment.

## Contract

R28 resting shield fit is approved. New request: cloak physics. Protected:
complete R28 C mounting body/equipment action, accepted shield size/resting fit,
R26 standing-relative sword angle, original fingers, mesh/action/material inputs.
Allowed: new cloth controls, verified actual collision copies, native bake and
frozen garment displays. Success needs an attached, moving cloak/mantle across
the complete mount, multi-angle review and explicit contact limitations.
No whole-action approval, export/install or game operation follows from a bake.

## Observed Baseline

R28 C SHA `0e4ced71adf2b8018adc267924f518dc79adedf33444019f7883c22ea413384d`
from `4586d73e`. Inspection found the actual two visible R24 garments have 145
absolute keys and no live Cloth; this is intentional frozen playback, not a
current native re-bake after subsequent arm and torso edits. In nine measured
phases the mantle intersects the helmet and pickup arm/shield; the cape crosses
horse/rear barding in part of the pickup. Exact counts remain in private
`inspection.json`. This does not establish every crossing as visible/undesired.

Root-cause confidence: high for stale transported cloth, moderate for the old
coarse-cage display embedding aggravating contacts. Detailed interpolation can
cross a collider even when cage vertices are clear; past native cage contacts
show the embedding is not the sole cause. No claim that HDR or a new texture
caused physical crossing. Original failed R22/R23 trials remain unchanged.

## Narrow Candidate And Gates

R29 simulates the detailed single midsurfaces (1,425 mantle / 5,265 cape points),
not a new inflated body or an unconstrained rig. The existing source shell is
reconstructed around raw native samples. Only the neckline is fully sewn;
disclosed shaping springs remain on free panels. Actual equipped moving
surfaces use half-frame copies with Collision after shape deformation.
One isolated steady +Y headwind, noise zero; old fields are excluded.

`preflight.py` must reject frozen input as a new-bake setup, accept the actual
native setup, reject removal of body collision, reject wind noise, then accept
the restored setup. It does not reject valid frozen playback. `audit.py` reopens
both files, measures all original geometry/actions/native half-frame poses,
actual collision copy correspondence, neckline attachment and frozen playback,
and reports full detailed surface crossings at declared phases. Material/image
checks are separate. Keep native samples, fitted displays, raw renders, decoded
media and script hashes distinguishable. A successful bake is not contact proof.

Rollback: original R28 C is immutable; new garments/caches/output are private
and separate. No runtime paths or other chats' files are touched. Reviewer must
inspect complaint-focused phases first, then every decoded multi-angle preview
frame. Author verdict remains pending for this new cloth pass.

## Published Context

Blender's [ClothSettings API](https://docs.staging.blender.org/api/current/bpy.types.ClothSettings.html)
defines mass per vertex, not total garment mass. R29 preserves old coarse total
solver mass while changing resolution; this is a local comparison assumption,
not a physical fabric calibration. The [collision manual](https://docs.staging.blender.org/manual/en/latest/physics/collision.html)
requires Collision on participating obstacles. Those sources inform setup, not
a promise that these settings produce a visually acceptable native simulation.

## Retained Construction Failures

- A stopped before physics: posed body loop triangulation changed even though
  polygon topology was stable. The fix preserves actual polygons and their
  deformation, not a frozen arbitrary triangle diagonal. This does not relax
  vertex or polygon correspondence. `build-a.py` is retained privately.
- B completed the detailed mantle (55 full pins, measured collar error 1.30e-6 m,
  finite native samples) but the detailed cape solver took about 12 seconds per
  preroll frame. Its owned process was stopped; input/setup/cache and mantle raw
  samples remain intact. No full B cape or completed B action is claimed.
- C stopped before physics on an incorrect uniform-thickness assumption.
  Reinspection of protected R28 keys measured mantle half-thickness
  1.927-2.401 mm and cape 0.243-1.500 mm, with 90% of each near 2 / 1.5 mm.
  The selector now preserves those actual values; it does not inflate the body.
- D reuses B's completed detailed mantle, reconstructs its current R28-thickness
  shell, and simulates the original cape grid against that actual mantle and
  current body/equipment. Cape detail uses triangle-frame transport with normal
  offset bounded to 2 mm. This is a native cage plus display transport, not
  a full-resolution cape bake. Protected source meshes remain untouched.

Both original detailed-mantle and selected-cape setup tests exercised rejection
of missing body Collision and wind noise, then accepted restoration. Valid
frozen R28 playback is intentionally rejected only as a new native-bake setup.
Original and executed recipe snapshots, partial caches and source inspection
are separate from the eventual saved candidate/contact/visual evidence.

D's production stills were rejected by the agent: weak-support cape collapsed
against the upper back. Fresh numeric asset/pose preservation passed, but did
not establish a usable silhouette. A second defect was reproduced: B updated
the active garment bank in memory but did not serialize it before its
intermediate setup save. D therefore hid the old R24 mantle, not B's visible
prototype. The obsolete thick mantle and new thin mantle both rendered. The
contact audit exposed that extra named target; its thousands of crossings must
not be misreported as contacts against only the selected garment pair.

`visibility.py` rejects actual D, hides only obsolete garment copies, then
rejects an injected duplicate (RED/GREEN/RED). All unrelated render visibility
must remain unchanged. Intermediate saves now serialize the active bank.
Clean-D stills were inspected separately: removing the duplicate does not cure
cape collapse. E re-bakes with the same mass/stiffness/damping/wind/collider
settings but .40 mantle / .30 cape shaping floors instead of .10 / .04. These
are disclosed authoring supports, not a calibrated physical-material cure.

## Selected F Evidence And Open Risks

Selected F hides only the obsolete B mantle; the original 196 meshes, 81
actions, 78-bone rest rig, 287 native half-frame pose bases and equipment
transforms are unchanged. Separate semantic asset scanning within this
self-review preserved 209 materials and 47 packed images. The selected saved
scene has no enabled Cloth/Collision modifiers; raw/display playback error is
1.7745e-6 m, neckline error 1.2014e-7 m. Actual equipped collision copies match
frames 1, 95, 111 and 144 exactly at the measured vertices.

The 61 contact phases still contain 412-988 triangle pair crossings between
the selected cloth layers, plus body contacts near startup and frame 64 and
helmet/body contacts around frame 111. Counts do not classify intended sewn
overlap, contact severity or containment; they must not be called clearance.
Final twelve-frame raw RMS speeds .314/.384 m/s include carrier motion. Native
samples are not fully settled at the endpoint; review holds the baked final
frame rather than continuing live physics. Contact/fold cleanup stays open.

Repeatable lessons implemented here: serialize garment-bank changes before
intermediate saves; assert exactly one selected visible garment per role;
retain actual polygon correspondence instead of asserting pose-dependent
triangulation; reject stale/frozen inputs only for new-bake setup, not playback;
and keep native samples separate from transported detail and review timing.
The local supports and this candidate are not universal cloth defaults.

Visual self-review opened the matched before/after and all 98 decoded paired
GIF frames (49 mounting phases, four cameras, twelve paginated sheets). Cape
lift and trailing silhouette remain visible through the climb; the collapsed
upper-back pack and duplicate mantle are absent. Broad/angular folds and
layer overlaps remain near the shoulders and shield pickup. The unchanged
source handoff has a brisk held-shield transition around frame 106; preservation
does not approve its timing. No author verdict or whole-action closure follows.
