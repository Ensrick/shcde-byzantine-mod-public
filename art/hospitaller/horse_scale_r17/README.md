# R17: Larger Crusader Mount

State: PROPOSED. Author requested a larger horse, not a smaller knight.
This is a static proportion and dependent-seat candidate; not mounted animation,
FINAL, sprites or an install. The R16 material cleanup is separately 3D-APPROVED.

## Candidate

Trial E enlarges the horse, rig, barding, saddle, irons and fittings uniformly
by 15 percent about the actual hoof floor and saddle projection. It changes only
this private mounted scene, not the horse used by Border Rider or Cataphract.
The unchanged-size rider is lifted 205.488 mm with the seat. Only six seated leg
pose bones are adjusted to the actual enlarged irons; foot orientations, upper
pose, fingers, weapon/shield and all rest matrices remain protected.

Wider leg rotations also deform weighted cloth. A reversible shape key on the
current rider compensates that deformation without changing its mesh Basis,
weights, UVs or materials. It retains the 871.610 mm outer-skirt width, lifts the
side hems by at most 152.681 mm, and locally moves cloth forward by at most
46.000 mm to clear actual legs. This is explicitly **static** fitting; it must
not be treated as a solved riding-cloth system or reused on motion untested.

## Checks And Limits

Fresh-open verification checks all 102 raw meshes, 131 material networks, 43
packed images, all pose/rest matrices and 108 appearance combinations. The 19
mount-object transforms are the same uniform affine change; evaluated mount
surfaces and seven held-prop/upper-garment surfaces are checked independently.
The rider's root scale stays 0.4. No hand/grip or cloth texture change is allowed.

The R15 internal garment checks return to their source counts: zero outer/leg,
mail/leg, cloth-layer and selected lance/shield/cape/mantle crossings; the same
45 upper mail/tunic pairs remain. Actual boot floor/iron gaps are 8.832 mm right
and 3.195 mm left; low-band horizontal centre errors are 4.688 and 21.513 mm.
These sampled landmarks are not proof of full boot enclosure or anatomy.

Extended contact checks expose many horse/saddle/underlay/barding intersections
in both source and candidate. Some counts improve and some worsen; the complete
intersection gate therefore **fails**. Segment/triangle checks exclude containment
and coplanar contact and are not a moving-cloth test. The inherited lowest hoof
remains 4.160 mm below scene zero; no ground plane or renderer offset was changed.
The candidate is reviewable for proportions, not cleared for a mounted atlas.

## Review And Reproduction

Use Blender 5.2.0 LTS, build fbe6228777e7, headless with `-t 4` and
`--python-exit-code 1`. All scripts accept paths after `--`; Python composition
uses Pillow/NumPy. No desktop, game or Steam launch is part of this round.

1. `inventory.py SOURCE INVENTORY_JSON` is read-only.
2. `build.py SOURCE NEW_OUTPUT_DIR` creates a packed derived scene and receipt.
3. `verify.py SOURCE CANDIDATE NEW_CHECK_JSON` reopens both scenes independently.
4. `measure.py SCENE NEW_CHECK_JSON` measures actual seat, boots and mount contacts.
5. `mounted_skirt_r15/check.py SCENE NEW_CHECK_JSON` checks the inherited garment regions.
6. `render.py SCENE NEW_RENDER_DIR review` renders ten beauty/mask pairs.
7. `compose.py BEFORE AFTER PALETTE NEW_REVIEW_DIR FONT` applies the native RGB
   formula, tests paired alpha and produces comparison/angles/fit/teams/native sheets.
8. `record.py REPO PRIVATE_ROOT PALETTE FONT MANIFEST --inspected` records actual
   checks and hashes after every final sheet has been opened and inspected.

The source is the exact R16 packed candidate, SHA-256
`53631b12ea8d1108057f1a9f2fbe2e7b3c76d7a892651c23db53beed191d1992`.
The private scratch manifest identifies trial E and all preserved trial evidence.
Return to that source to undo the entire round; the original cloth Basis and
packed material rollback bank also remain in the candidate. Shape-key value zero
undoes only cloth fitting, not horse scaling or seated legs.

The human-authored purchased rider and Kenchoo horse are preserved source
benchmarks, not endorsements of prior AI fitting quality. The workbench found
no registered Hospitaller riding route or installed riding clip; no motion was
invented in this round. Purchased rider redistribution rights remain unresolved;
Kenchoo is CC BY-NC-SA despite the inherited object's misleading CC0 name;
Naminoff tack is CC BY. No licence-cleared public model release is claimed.

## Rejected Trials And Lesson

All trials remain private, each built from the same untouched R16 input.
Trial A left legs fixed: boots hovered 106/113 mm above the enlarged irons and
leg/mount intersections increased. Trial B fitted boots but widened the weighted
skirt to 1.080 m and introduced garment collisions. Trial C preserved the skirt
surface exactly, exposing knee intersections. Trial D's smooth hem lift reduced
but did not remove them. Trial E changes method: reversible skinning compensation
plus bounded, actual triangle-based local fitting and a fresh-open rejection check.

Uniform mount scaling alone is not rider fitting. Check actual seat and irons,
not object origins; changing leg poses must also check garments weighted to those
legs. Compare fixed-world cameras: independently cropping and fitting each unit
to a cell would hide the size change. Neither a preservation pass nor a reduced
contact count certifies the complete mounted pose.
