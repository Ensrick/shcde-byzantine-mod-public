# R136 internal failed-change review — 2026-10-08

Owner/reviewer: Sol. This is a self-audit, not an independent review. Related
open issues: U-BOR-01, U-BOR-02, U-BOR-03, U-BOR-06. No live test was attempted.

Author's contract: "try to get the bow mounting fixed across all animations,
and then go ahead and do the idle animation, have them ready for preview."
Preserve the approved R135 assembly, model/fists, existing complete actions,
cape, masks/materials and grounded death endings. Deliver new preview copies.

## Reproduced findings

1. **Check infrastructure:** Blender library loading mutated the requested name
   list into objects. Subsequent reopen checks used stale RNA references and a
   tree call treated an already resolved object as a name. Logs record these
   exceptions. Failed copies remain private; no source was overwritten. Copy
   the library name list, store plain names before reopening, and resolve each
   object again from the new scene. The corrected saved-scene checks pass.
2. **Preservation:** copying visibility actions left two original zero-user
   actions subject to Blender's save cleanup. `action_diagnostic.json` shows
   missing originals with no changed curves. Keep original actions as fake users
   before making owned visibility copies. The unchanged-curve gate remains strict.
3. **Semantic grip probing:** the armor did not own hand weights, a valid palm
   had four fully weighted vertices, and bind indices differed after a mask
   modifier. Probe the actual visible evaluated arm mesh and a noncollinear
   selection. No hand edit followed this probe: the inherited relaxed bow wrist
   would point the lance down across the horse, so reuse the complete approved
   lance arm pose instead. Bone-helper names absent from the old clip must be
   explicitly nonanimated ANAT_ helpers; animated bones cannot silently disappear.
4. **Initial native entry point:** the full motion setup requires the original
   uniform-scale reference file at startup; a factory-empty scene fails its
   original-fist source assertion. Rerun with the exact reference. A single empty
   Blender startup crash during read-only diagnosis was separately retried and
   did not change art.
5. **Cape seed:** the raw R60 cut required approximately 124 mm of initial fit,
   exceeding the unchanged 90 mm guard. This repeated a documented R133 raw-cut
   failure; the general recipe was an inappropriate seed for the lance pose.
   Preserve `*_failed_raw_cape_fit.json`. Transport the already settled lance
   cape by the chest, then simulate fresh. Both corrected input fits require
   zero displacement; no threshold or physics quality was relaxed.
6. **Death clocks:** the original small case uses a native drop while the body
   capture has only 85 phases and then holds. Reusing that short clock sampled
   the case too early, with a reproduced 0.310 mm final discrepancy. Use a
   separate full-range equipment capture through the original final scene frame.
   While attached, derive the geometry from the actual saddle. Blender absolute
   key times accumulate float32 error and are read-only; `key_time_probe.json`
   reproduces 0.001953125 clock-unit error at key145. Key the new clock to each
   actual generated key time, keeping the endpoint/ground guards unchanged.
7. **Death visibility interpolation:** setting every channel of the new straps'
   action to CONSTANT inadvertently stepped their shape-key clock. The actual
   probe at frame100.5 measured case clock95 but strap clock90 and reproduced
   up to35.2mm attachment error. Only hide_render receives CONSTANT interpolation;
   the equipment clock remains LINEAR. The same whole/half attachment regression
   passes the corrected copy, and both original final case surfaces are retained.

## Acceptance matrix and review

| Requirement | Evidence / state |
|---|---|
| Approved source untouched | Source hashes bound in inputs/approval and rechecked by audits |
| All current source actions fitted | Thirty receipts; complete input enumeration, not a claim of all future variants |
| Existing non-equipment motion/data preserved | Reopened curve/data digests and selected evaluated surface comparisons |
| Actual saddle/case attachment | Every whole/half phase, death release boundary included |
| Death drop grounded ending | Exact final case surface comparison, original native drop preserved |
| Native spear idles / original fists | Complete source poses, 641 reopened phases per idle |
| Fresh cloth and masks/shaders | Fresh simulation, saved captured-display comparison and surface contact checks |
| Visual source acceptance | Pending author review of exact rendered scenes |
| Sprite assignment / all coats / game behavior | Outside this preview; still open, not installed |

The executable regressions stop on failure; failed trial files/receipts and raw
logs are preserved. Log hashes and private candidate hashes are collected in
`review_manifest.json`. Root-cause explanations above are local reproductions,
not hypotheses about live behavior. Remaining limits are listed in README.
Rollback is simply selecting the immutable approved R135 checkpoint; no runtime
or installed file was changed. No issue is closed by this self-audit.
