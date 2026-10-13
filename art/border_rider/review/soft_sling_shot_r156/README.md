# R156 soft sling on the forward shooting action

**Historical failed source.** R156B retains quarter-frame body crossings and
robotic clearance-branch changes; the author rejects that motion. It is not a
deliverable or an installed correction. See ../back_slide_r157/README.md for the
separate anatomical back-slide C candidate, its valid action window and current
review state. Original failed scenes/media and raw receipt hashes stay preserved.

**Forward source preview only, author review pending. No export, installation,
runtime, active-bank replacement, game or desktop work.**

The author accepted R155's shown static right saddle-side lance placement:
“Much better, avoid jagged and rigid bit of the belt on the lance. Let's see
him shoot with that”. POSITION_APPROVAL.json freezes the exact source/media.
This approves the shown position only. The sling and shooting carry remain
separate review items; R154's rejected top socket stays rejected.

The new scene preserves the complete original R147 standing-forward shot,
including rider/fists, horse, cape, bow/shield, geometry, UVs, materials, keys,
drivers and action clocks. Only three new equipment meshes and their guide
are added. Full2.76m lance; lower end follows the actual saddle/tack frame at
the approved R155 right-flank position/height. At the saddle bearing its X
stays within the approved right-side region. No socket, saddle tie or bracket.

## Sling and carry method

The existing R155 torso wrap is measured from the actual coherent mesh,
converted into the captured chest-clasp frame, resampled by arc length and
smoothed. Whole-center surface projection follows the original torso/cape
envelope; corners are not individually shoved into different directions.
Cubic connectors join the upper/lower shaft cuffs with continuous tangents.
The25mm-wide3mm-thick ribbon uses gradual parallel-transported width frames
to avoid hard roll changes. It bends with the protected torso motion; its
ends stay on the rigid pole. This is a smooth, fitted geometric drape, **not
free native leather physics**. No new cape simulation or pose rewrite occurs.

The pole axis follows the measured upper support within a small bounded search
near the approved rest axis, retaining the saddle-side lower anchor. Actual
evaluated horse meshes, hands, upper outfit, skirt and legs are hard clearance
guards; the selection is explicitly asserted nonempty/complete. Cloth and tack
intersections are still recorded, not hidden or declared accepted contacts.
No fitting failure authorizes moving the pole far outboard or warping the actor.

## What was checked

The saved-source audit reopens the exact protected scene and candidate. It
checks209 original meshes/hosts,80 material/texture bindings,35 source actions,
and9 evaluated original poses with26 visible actor/gear meshes per pose.
The corrected B four-second shot has481 uniformly spaced quarter-frame samples for
new-equipment contacts, lower anchor, bearing side, shaft rigidity and curve
bends. Read saved_audit_B.json for actual passes/failures and exact intersections;
exit0 means audit completion, not visual/physical acceptance.

Both native GIFs show the whole four-second draw/release/recovery from three
fixed cameras. The full view includes the entire horse and lance; the closer
view makes sling motion readable. All six40-frame decoded sheets and the
four-phase closer sheet were inspected before sharing. Native sprite lighting
and original materials are used. Composition adds gray backing and labels only.

Coverage is **standing-forward only**. Other seven relative aims, riding and
independent horse clocks, all coats/shields/facings/layers, interruption joins,
final export/runtime/install/live QA remain open. No bank-wide approval follows
from one source preview. U-BOR-01 stays open; prior scoped approvals retained.

## Reproduce

Use hidden headless Blender4.4 through ../rested_carry_r149/run_local.ps1 with
fresh log tags, two threads, and wait for actual exit before dependent work.
Existing scene/media destinations refuse overwrite.

1. setup.py freezes the R155 approval and claims only this correction.
2. build_B.py records the approved actual sling/guide, preserves the R147 source,
   then captures241 new gear poses against its exact original source clock.
   Each phase also guards the adjacent quarter phases with a2mm BVH margin.
   The native absolute keys retain Blender's default10-unit spacing; the new
   gear driver uses source_clock*2.0 to match half-frame captures. The original
   clock is untouched. probe_shape_clock.py checks actual native key spacing.
   probe_dense_clock.py measures all241 keys: native floating drift peaks at
   .005615 timeline units (.000281 source frames). The guard bounds roundoff
   below .01 units; native interpolation and complete saved clearance are
   separately checked. Direct floating equality was an incorrect assertion.
   The raw gear and reference caches are in _work/*.npz.
3. audit_B.py independently reopens both exact scenes and runs481 phase checks.
4. render_B.py creates240 native images:40 times×three cameras×full/close views.
   compose_B.py creates the two40-frame GIFs and six decoded sheets. Open every
   sheet and close phase proof, not just a GIF's first frame.
5. finish_B.py binds source, audits/media, original approval and verified backup
   in C:/CodexArtBackups/border-rider/soft_sling_shot_r156.

An internal early attempt guessed “Horse”/“Lower” names rather than the actual
captured mesh identities. It was stopped before saving. The preserved
build_A_incomplete_guard.py and br_r156_forward_A log show that attempt. The
corrected builder names all nine actual evaluated horse/body meshes and
asserts their presence; the reopened audit checks the same set. A partial or
absent anatomical selection cannot be treated as a pass.

The saved A source passed integer contacts but failed at755.5,782.5 and785.5.
CONTINUOUS_CLOCK_FAILURE_A.json binds its exact failed source/audit/media.
B's first runner tried to set ShapeKey.frame, which is read-only; it failed
before saving. Its script and error are preserved. A later runner also failed
while hashing a texture with read_bytes under memory pressure. The isolated
streaming_hash.py uses the same SHA256 with bounded1MiB buffers; no shared
helper is edited. A local import-path error is retained in the worker log.
The corrected builder asserts one captured pose per phase and241 complete
poses before creating keys. Worker completion, saved-source audit and rendered
media are separate gates; a launch/session label never certifies a result.

Process lesson: soften a strap's measured centerline and transport a coherent
cross-section. Smoothing rendered pixels or pushing separate ribbon corners
does not repair rigid bends. Preserve the approved bearing and actor clock,
and review complete motion before broad propagation.
