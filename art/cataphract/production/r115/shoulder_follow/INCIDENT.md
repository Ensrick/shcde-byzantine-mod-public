# R115 forward-thrust shoulder follow, 2026-10-14

Author report: “Something on the shoulder remains static or seems to deform as he moves”.

The reported review is `forward_cuffs_D_front_arms.mp4`, from native D
`1e99f7be4692cb29c36b94bd4cdb589e9a3a0c801c3f848af2cd485ea07140c6`.
The source-specific cuff fit is not author-approved. Preserve this exact scene,
media and receipts; no game package was installed. This is a 3D review failure,
not an observed live-game failure. Original R114 approval remains scoped.

Investigate the visible shoulder armor, chest strap/clasp and sewn cloak edge
through the complete native forward thrust, including recovery. Distinguish
actual skinned geometry from independently attached props and frozen caches.
Reproduce the defect on the unchanged D/native action before making a separate
candidate. The intended shoulder parts should follow the rider's shoulder/chest
without stationary stray pieces or unintended flattening/stretching.

Protect original hand coordinates/finger poses, action curves, rig rest and
controls, cuff geometry, textures/UVs/materials, horse, weapons/shield and native
cloth/plume motion. If the cloak attachment itself is faulty, diagnose its root
separately before changing a complete cloth cache. No source overwrite, sprite
export, game/runtime/dependency write or desktop control.

Initial status: INVESTIGATING. Visible symptom reported by author; cause unknown.
Full action, multi-angle production-material self-review and author verdict are
required before propagation. Numeric motion/attachment measurements alone do
not certify a natural fit.

Actual reproduction: native source has hip-only (`pelvis:1`) skin at the upper
shoulder/collar. The original R83 builder's no-eligible-neighbor fallback assigned
the hips. Adjacent chest skin turns during the thrust; these vertices lag behind.
The reproduced upper edge at45.5 grows42.58 times its entry length. Ray hits and
source component/skin records are in skin_diagnosis.json; original201 phases in
ignored _work/baseline_torso.npz. This defect is inherited from the older outfit
binding, not caused by the cuff-only coordinate change.

First builder execution E0 stopped before mutation/save because it iterated
Bone objects where the pose collection required names. Preserve failed recipe
at _work/failed_build_E0/build.py and logs at ../_work/shoulder_build_E.*.
The narrow execution correction uses the actual named collection keys; source,
selection, fitting gates and protected regions remain unchanged.

E1 stopped before a saved candidate: one upper collar point had no eligible
body-skin neighbor within65mm. The attempted nearest-skin interpolation is not
an adequate attachment definition; retained recipe/logs are in
_work/failed_build_E1 and ../_work/shoulder_build_E1.*. The premature check runner
then failed on the correctly absent candidate receipt, changing nothing.
E2 uses the actual semantic attachment: these upper cuirass/collar points follow
spine_03 (upper chest). Their source entry geometry is preserved through exact
skin inverse, rather than extending a neighbor-search radius. Complete affected
edge strain, untouched regions and visual gates remain required.

Saved E (native11ec3d02) is REJECTED by the unchanged complete strain check:
max18.33. The arbitrary1.85m crop cut across separate lower hip-skin islands and
introduced a new strain boundary there. Keep E native, raw measurements and the
actual scripts/receipts in _work/rejected_E; do not render/promote it.
The new read-only region probe resolves the actual complete graph-connected
hip-only islands (including welded duplicate positions) seeded at the collar:
three islands,27 vertices, all at1.993..2.024m. These are separated from lower
natural hip-skin regions. F repairs these complete small islands only; no height
slice, nearest-neighbor extrapolation or relaxation of the final strain gate.

Review encoding initially stopped before writing media: the read-only helper
named inspect.py shadowed Python's standard-library inspect during numpy import,
which then attempted to import bpy outside Blender. This is not a dependency
installation failure. The exact former helper is preserved in commit6fc33f2620
and _work/failed_compose_import/inspect.py.txt; rename it inventory_native.py.
Use the unchanged existing numpy/Pillow/ffmpeg runtimes, with no installation.

The ledger recorder initially refused a shared ISSUES row: its working status
was staged, while HEAD/index still said open. No ledger/commit changed in that
attempt. Edit only the exact common evidence suffix in all three versions,
retaining each version's status and unrelated staged work. Official board render
and validation run in the isolated snapshot as before.

The evidence suffix itself begins within the cell because working-tree evidence
also has an unrelated inserted note. Its actual4572-character common suffix is
unique in all three files. Append within its evidence cell (before the preserved
acceptance cell), without requiring that suffix to start at a table delimiter.
Both guard refusals left shared ledgers unchanged.

The exact two-path helper rename committed as389b1a07 using git's --only private
index. Git then automatically started a geometric repack; its inspected owned
pack/repack/maintenance descendants were stopped so this art task did not leave
unrequested repository maintenance running. The rename commit succeeded and no
history, original pack, game file or dependency was removed or replaced by us.
