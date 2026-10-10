# R11 Scoped Trial Review

No installed bytes, game logs or desktop state changed. R10 source and all earlier
reviews remain immutable. The user's new correction is limited to the three
shield sizes, axial sword length and closer connected right arm.

## Entry-Point Trial A

The first build stopped before opening or editing the source:

```text
ImportError: cannot import name 'fit' from partially initialized module 'probe'
```

The new inventory module was also named `probe`, shadowing R9's existing helper
when the prior builder imported it. The read-only inventory had run successfully
as `__main__`, so it did not expose the name collision. Rename only the new
module to `equipment_source.py`; retain the existing R9/R10 helpers unchanged.
The corrected native entry point must execute and reopen its output before any
result is published. No A candidate directory or scene was produced.

## Acceptance And Coverage

Trial B retained its native `candidate_b/rejected.json`: inward-only upper-arm
rotations of 10/8/6/4 degrees passed the guard but caused actual blade, guard or
glove intersections with the inherited static cloak. All were rejected before
saving. No garment or contact threshold was changed. Trial C adds bounded
forward upper-arm pitch and preserves the blade's down-forward orientation;
the native wrist limits, rigid hand mount and all original fingers still apply.
Actual contact checks, not elapsed time or a successful guard, decide the trial.

Trial C preserved `candidate_c/rejected.json`: keeping an exact world-space fist
orientation during forward upper-arm pitch pushed wrist bend above the unchanged
30-degree rest limit (31.73 to37.40 degrees). All eight candidates stopped before
saving. Trial D permits a bounded fist/whole-weapon turn around the blade axis,
not an independent sword turn or new grasp. Blade direction, finger channels and
hand-relative mount remain protected; native wrist bend/roll checks stay unchanged.

Trial D's48 bounded attempts also stopped before saving; keeping the blade
direction mathematically identical still left wrist/cloth conflicts. Retained
`candidate_d/rejected.json` distinguishes guard refusal from actual contact
failure. Trial E permits a small side/down change in the whole fist-and-sword
orientation, within the original down-forward blade bounds. It does not widen
the guard or rotate the sword independently inside the fist.

Trial E's24 attempts were refused by the same guard before saving. F uses a
coupled three-axis upper-arm rotation with the original wrist and forearm local
quaternions completely unchanged. This moves the whole chain forward and inward
instead of independently correcting the hand. The blade may point slightly
inward while still respecting all original down-forward rest bounds. The actual
saved arm positions and orientations, not a single-axis label, are recorded.

F's five candidates kept wrist bend at29.005 degrees but exceeded the retained
blade lateral bound (0.416 to0.578 versus0.4). `candidate_f/rejected.json`
preserves the exact directions. G reduces coupled shoulder yaw/inward rotation
to respect that bound without changing the native forearm or wrist pose. No
source scene, guard limit or garment surface has been modified by these trials.

G passed the native limits but its four inward rotations still crossed the
cloak front beside the grip. The read-only `inspect_arm.py` reproduction locates
those actual cloth patches and confirms the cloak has only Smooth/Subsurf/
Solidify, not live Cloth. H solves the native upper-arm/elbow together from their
actual source axes and lengths. Candidate prediction is compared with the actual
rig before acceptance. The wrist/fingers stay exactly unchanged; elbow flexion
remains subject to the original active hinge/IK guard. No cloth retuning/deletion
or source replacement is used to silence these contact failures.

H found no analytic candidate under its hand-forward search restriction and
stopped before saving. That spatial guide was too narrow, not a native-joint
failure. I searches additional elbow flex/swivel values within the unchanged
native bounds and allows its guide hand Y up to0.1. Actual cloak/body contact
checks and all anatomical limits remain identical; the guide does not waive them.

I also found no candidate with the wrist held exactly in R10's29-degree bend.
J includes a reduction of that existing bend (5/10/15/20 degrees, never an
increase), with original fingers and sword-to-fist mount retained. The anatomical
guard checks the actual evaluated bend/roll and source-rest constraints before
contacts or keys. This is a wrist-relaxation fit, not preserved wrist quaternion.

J likewise found no unchanged-cloak candidate under those search guides. K keeps
the modest10-degree connected upper-arm tuck with the native forearm/wrist
quaternions unchanged. It preserves the entire original cloak as a hidden source
checkpoint and derives a localized static right-hand clearance surface using
actual Solidify/equipment triangles. Only contact-neighborhood vertices below
the shoulder attachment move outward, with a feathered boundary. Original UVs,
materials and mantle remain unchanged. Body intersections may not increase.
This explicitly changes the static display drape, not the native physics bake.
It expands the originally intended preservation scope by one derived cloak;
the checkpoint remains protected and the alteration requires visual review.

K stopped before fitting because the obsolete analytic search assertion was
still ahead of the new drape branch. L removes that unused search from the final
entry point; it performs the bounded connected tuck and independently gates
the derived drape. No K scene exists or was shown as a result.

L's local outward-X drape did not converge within80 bounded iterations, so it
stopped before saving a scene. M tests a rearward local drape instead, retaining
the same contact/body/shoulder/movement gates. It persists every actual contact
iteration to `cape_fit_progress.json` before a refusal, so a failed fit no longer
loses its diagnostics. This is a directional fitting trial, not a physics result.

## Extra Arm Tuck Not Promoted

M's rearward fitting also failed within80 iterations. Its persisted contact
history starts at blade92/guard68/grip86/pommel0 and ends55/92/55/712, so it is
not a correction. No fitted cape or extra arm pose is promoted. N restores the
exact protected R10 pose and garment, and performs only the requested blade
length and three shield size changes. Extra arm tuck remains explicitly
UNFINISHED in its receipt/work item and report to the author. No passing gear
checks or silence may be interpreted as approval/completion of that requirement.

Heater 1, all cloth/materials/UVs/fingers, original actions, left chain and native
joint constraints stay protected. The blade contracts locally about its root;
its transverse coordinates and other sword parts remain unchanged. Three boards
enlarge around their top edge; actual handle/strap mounts remain fixed and their
stand-off support ends are refitted to board backs. The upper-arm change must
pass the unchanged native rest guard before new static keys are written.

Saved/reopened fractional static phases and actual equipped contact checks are
required. Multi-angle native-material renders still need author approval. This
is not full action, cloth physics, sprite export or in-game acceptance. Inherited
back-cloak/body debt remains open. Review is a single-agent self-audit.
