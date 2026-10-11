# R32 adjoining-arm coverage review

**Author report:** “Better, I just noticed his arm appears to not connect properly
to the elbow of that scale armor.” R31 waist improvement is retained. The new
reported defect is at the arm/elbow covering; it does not revoke preserved body
motion or authorize rebuilding the model.

**Preserved source:** R31 native SHA256
`6257c32855b2f5b8ddc4f5329e38a24316e66ee1a600fd2b4bf032b50b7a2112`,
commit `3a04c8a3c755707482a3e80877b7a40081ec6376`. Its native, original review
frames/GIFs and readback-verified Downloads zip remain intact. No R31 sprites
were exported or installed, so this is an author 3D-review defect rather than an
installed runtime failure.

## Known gap in the prior checks

The R30 donor assembly checks tested finite coordinates, unchanged evaluated
surface counts, normalized same-limb weights, original hands/rig protections and
contacts with chest/waist/mace. R31 correctly froze those arms during a waist-only
change. Neither check verified the *relationship* between the upper sleeve,
lower elbow sleeve and original rigid bracer across motion. Those per-object
passes therefore cannot establish a continuous-looking elbow connection.

That coverage omission is reproduced directly in the prior check code. It is
not yet proof of the geometric cause of the visible defect. Donor component
mapping, axial/radial fitting, modifier behavior, skin weights and adjoining
surface coverage must be measured on the actual R31 assembly before correction.

## Required new prevention

- Capture adjoining surfaces and actual posed landmarks before fitting. Check
  both arms; do not infer anatomical regions from object names alone.
- Freeze nonempty source-ID elbow regions and the exact permitted fields.
  Protect all R31 waist dictionaries, original arms/hands, arm rig, actions,
  bracers and weapon grip. A whole mesh exemption is not a prescription.
- Test local coverage of the joint region rather than treating constant surface
  counts, nearest-point distance, zero triangle crossings or normalized weights
  as proof of a connected-looking garment. Label assembly overlap separately.
- Evaluate actual moving world surfaces with the production visibility state;
  hidden reference geometry needs explicit participation and is diagnostic only.
- Keep matched source/candidate close views and complete walking frames. A
  single front frame or a numerical improvement cannot close this defect.
- Reject deliberate waist weight changes, body/hand stretching and altered
  protected bindings. Keep unsuccessful fitting natives/receipts intact.

The following entries record the measured cause and rejected trials. The
selected fitted underlayer is a proposal for author review, not final whole-model
acceptance. No game, desktop, runtime, deployment or shared art pointer changes
are part of this round.

## Reproduced adjacency failure and rejected fixes

Matched native true-side views show the recessed dark triangular transition on
both arms. Exact rest-plane sections find a closed41-point original-arm elbow
section, but only open26-point upper armor arcs and two open7-point lower arcs.
Therefore overlapping bounds and the mean of open sleeve vertices cannot
establish a closed, centered elbow covering.

The two-lower-shell Preserve Volume trial is visually insufficient. It retains
the left opening and adds a downward folded point on the right. It is preserved
and rejected; no global skin mode change is selected.

The co-only recenter fit changes87 left/84 right existing lower-cover vertices
and retains all weights/other geometry. Root and donor both reject its native
true-side appearance. Independent **actual native** replay at all241 phases
also finds left center-ring coverage worsening31/32→29/32, while the adjacent
+2cm ring improves29/32→30/32; right coverage is unchanged. This is a concrete
coverage regression, not approval from an apparent centering improvement.
Both frozen prescriptions and failed natives remain intact. See
`FIT_V1_REJECTED.json` and `audit_join/fit_v1_comparison/` evidence.

The revised hypothesis is missing local underlayer coverage: clone only the
original-arm elbow section under the unchanged scales and cuff. Separate source
subset/binding guards must protect every existing object exactly and prescribe
the two new bounded surfaces. Native geometry and complete visible motion must
verify the result before it can be proposed; author acceptance remains pending.

Controlled adjacency probes retain finite vertices and unchanged topology but
translate the armor away: the same source elbow-plane ray test drops31/32→0/32.
Empty selection is explicitly rejected. This demonstrates why the old finite/
surface-count checks were insufficient. Ray coverage is local anatomy evidence,
not a claim that every open boundary is a visible hole or that the full model
has passed every collision/action check.

The exact-source elbow patches close the visible opening but expose an oversized
plain tunic bulge through the narrower scale armor. Root inspected all six
actual side/quarter/two-phase images and agrees with the donor's rejection.
Native SHA256 `1e92b552193bf9f9bb96e3037acc7eba754ed87363edeeab913033ed8b805bd4`
and frozen subset plan `34c500119a2c998fc13b1ad8f2608800a81159d3f3abf13666cf4464f80ce704`
remain preserved. Exact source shape/motion is necessary authority for deriving
a new garment, but copying it does not establish that it fits narrower armor.
The next bounded fit insets only the new garment's radial profile and preserves
every existing body/armor object. A circular origin can lie outside a bent
source contour: the remaining right ray misses also occur on the full original
arm. They must not be zeroed by arbitrary geometry expansion.

An initial patch build failed before save because Object.copy with a replacement
mesh did not preserve the expected group-list layout. The corrected build
creates source-order named groups and assigns the exact source weights. The
existing source model was never modified. Keep this construction regression
alongside the completed raw/source-ID/binding guards; object copying is not
proof of a valid new mesh skin.

## Selected fitted underlayer and review

Only the two new cloth underlayers receive a source-derived radial inset of
0.72, preserving their source topology, UVs, skin weights and binding. Every
preexisting R31 surface and pose is held. Independent source/rest reconstruction
matches all 617 new coordinates exactly; no cumulative shrink is used. The
selected native is `patch_v3`, SHA256
`f68c4539d51339a7e89ae5d329e9bcd19549f6c6a40c0ce7c51cafedbe063ce6`.

Root inspected all six native elbow closeups, three full figure stills and all
180 native walking frames on nine original-detail contact sheets. The new cloth
bridges into the cuff without the rejected full tunic bulge. Source rear shoulder
opening and trim irregularities remain disclosed; cape hidden during fitting.
See `VISUAL_REVIEW.json` for inspected hashes, complete timing and limits.

The first fresh saved audit stopped during source-first modifier serialization:
Blender 4.4 Modifier inherits `keys()` but does not support IDProperties, raising
TypeError. This is an audit implementation defect, before candidate validation,
not evidence of model failure. Preserve `saved_audit_v1`, its log and frozen
helper bytes. A separately versioned serializer must explicitly record absence
of IDProperty support while still capturing every supported writable RNA field.
Do not silently suppress arbitrary serialization errors or overwrite old
authority to make a failing audit pass. Fresh audit evidence is published
separately after successful readback; author acceptance remains pending.

The v2 serializer correctly recorded IDProperty non-support, then stopped on
the Cloth PointCache collection referencing its own PointCache. Preserve the
v2 authority/helpers and failed folder too. This legitimate RNA backedge needs
an explicit stable ancestor-path reference, while writable settings are captured
once and genuinely unsupported/deep structures still fail. The next version
requires a read-only smoke capture of the actual Blender source modifier tree
before dispatching the full saved audit. Pure fake-object probes alone did not
exercise the real stock Cloth settings structure.

Two preliminary source-only v3 smokes found that stock PointCache interfaces
can share a pointer while exposing different RNA types, and that mathutils
numeric types can iterate through the sequence protocol without an explicit
`__iter__` attribute. Their failed outputs/helpers are preserved. The final
serializer uses typed ancestor identity (pointer plus RNA type) and explicit
native numeric types. It does not stringify unknown values or skip different
RNA views. Thirteen focused controls and an independent review pass.

The final actual Blender4.4 source smoke passes across117 objects/106 modifiers
and15 encountered RNA types, including Cloth, PointCache/PointCacheItem and
ShapeKeyPoint. Complete snapshots match exactly after a fresh source reopen;
canonical source state and source bytes remain unchanged, with zero saves.
Receipt: `audit_preservation/modifier_source_smoke_v3_complete/receipt.json`
under the external R32 evidence root, SHA256
`f750600fe6e5352702b692f650bf2e3357943cbbd2c63ef4156c8ffc55f4fdd2`.
This establishes serializer compatibility with the actual source; the separate
saved candidate audit and geometric/visual reviews establish the proposal.

The fresh `saved_audit_v3` candidate readback passes: all original signature,
raw surface, supplemental/rest metadata and writable modifier controls are
exact. All16 original tracked surfaces have zero native world-position error
over241 half-frame phases, including all4547 waist vertices,3315 original arm
vertices and2272 original closed-hand vertices. Source human-motion and
clavicle guards pass at every sample; protected palm/mace and arm-chain checks
are retained. The two added surfaces match the frozen source-derived radial
prescription and inherited binding. Zero native saves; source/candidate bytes
unchanged. These are preservation checks, not collision or author approval.

Independent actual fitted geometry improves left ring counts from
`[32,32,32,31,29,32,32]` to all32, supplying964 previously missing rays over
the241 samples. Right improves `[32,32,30,32,30,32,32]` to
`[32,32,30,32,32,32,32]`, supplying482. The remaining right proximal misses
also arise on the original bent arm; they are not a target for arbitrary
expansion. Both new patches have zero tested inclusive triangle contacts with
the four waist/chest surfaces throughout the cycle. Deliberate cloth-to-sleeve
and cuff laps remain. This bounded coverage/contact evidence supplements the
complete native visual review; it is not watertightness or all-action clearance.
