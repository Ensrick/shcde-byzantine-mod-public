# Greeting build V1: no actor changes

Owned Blender PID60088 exited1 after71.86seconds. Logs and completed wrapper receipt are
under `D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/build_v1`. The original R38 source
and every frozen helper remained byte-identical. Failure happened during constraint metadata
capture, **before any pose edits, action keys or native save**.

Cause: Blender4.4 `StringProperty` has no `is_array` attribute. The generic metadata collector
tested that property without checking its actual RNA type. V2 uses
`getattr(prop,'is_array',False)`. It still captures strings and all actual numeric arrays;
no constraint or check is omitted. Original V1 code and freeze stay unchanged. V2 adds stage
messages around the slow full original signature capture so a long capture is observable.

This incident is an offline preparation failure, not a rejected animation. It grants no
permission to weaken native limits or infer motion/model acceptance. The corrected job needs
the root's next exclusive resource grant. The saved candidate will still need independent
native action/contact checks and current-material previews.
## V4 orphan cleanup failure

V4 exited before motion keying or scene save because the cleanup helper deleted a Blender
data ID before removing the same RNA object from its Python pending set. The invalidated
object then failed hashing. V5 removes the object from the pending set first. It successfully
disposed the five newly imported mesh/armature/material IDs while retaining all originals.
V4 logs and frozen inputs remain unchanged.

## V5 phase 6 contact increase

The actual V5 native job exited with `Added equipped arm/weapon crossing` at frame 6:
`Lord_R30_Scale_lower_r/Lord_R14_Lamellar_Torso` increased by one BVH triangle pair relative
to standing entry. Original source, original fists, native bounds and saved actions were
preserved; no greeting scene was saved. Work/log receipt:
`D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/build_v5/COMPLETE.json`.

The inspection owner's shared original phase 240 surface witness also demonstrates existing
right armor/torso intersections, using an inclusive edge/triangle predicate. That predicate
is not automatically equivalent to Blender BVH. Existing contact counts never authorize a
new specific face pair. The source-aware red observer V2 will gather exact face identity,
bindings/materials, joint-local coordinates and complete half-phase geometry before changing
the right carrying arm. No armor changes or contact-count waiver are authorized.

## E22 observer V2 temporal failure

The source-aware V2 diagnostic reached original-source face/binding verification and fitted
through phase 24. It then stopped on a left shoulder step of **3.0527304245 degrees** against
its 3-degree temporal quality gate. Earlier phases also disclosed growing left-arm/torso
contacts; the initial right phase-6 increase was not the whole issue. PID 15292 exited with
code 1 after 75.125 seconds, and every frozen input/source hash was unchanged. No actor was
saved. Full surface arrays were not written because capture followed the fitting loop.

Receipts remain at
`D:/CodexArtWork/Lord_Remaining_Actions_R39/greeting/observer_v2_run2/COMPLETE.json`.

The next diagnostic V4 fixes **observability**, without changing the rejected fit: original
source metadata is persisted before fitting; every actual source target, control vector,
body/arm matrix and selected surface array is written before temporal quality checks.
Temporal failures accumulate as red observations. Original anatomy/fist/wrist/native-bound
and finite gates stay immediate. Projected half phases use direct component-linear pose
assignment, so no action curves or native candidate are created. Later saved action
interpolation requires a separate native audit. V3 preparation remains unlaunched evidence.

Correction must use the complete captured source path and a source-aware bounded global
curve objective, with actual geometry and temporal continuation. The existing-action owner's
audited batched-FK/B-spline approach is a candidate, not a transferable greeting proof.

