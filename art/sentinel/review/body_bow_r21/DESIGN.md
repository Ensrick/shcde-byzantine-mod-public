# Confirmed direction — 2026-10-02

The author requests whole-body participation and bending bow limbs during the
Sentinel shot. The follow-up explicitly retains the string as a reference and
requires feasible bow bending rather than an elastic string. R20 is a checkpoint,
not an approved shooting animation. Original body/gear, rest rig, fingers and all
earlier actions remain protected. This round permits a new full-body shot action,
dependent prop motion and local review-only bow-limb deformation.

Source: `../border_shot_r20/Sentinel_Border_Rider_Shot_R20.blend`, SHA-256
`6d38246f200b7764d74657487e4d769b5f81a922e531750397579c73e77e597a`.
R18 strap, R17 oval hip quiver and seven shield-pattern approvals remain separate
from motion review. No sprite export or installation is requested here.

Human references: [World Archery's recurve equipment description](https://www.worldarchery.sport/sport/equipment/recurve)
describes energy stored in bent limbs, finger release and maintained follow-through.
Its [technique discussion](https://www.worldarchery.sport/news/149488/9-common-recurve-archery-mistakes-and-how-fix-them)
describes back-shoulder movement with stable posture/front-arm support.
Modern sporting equipment is a mechanical/movement reference, not a historical
Byzantine reconstruction or a certificate for this local animation.

Implementation proposal: distribute the existing chest turn through the hips,
settle and shift the pelvis through preparation/draw, and solve both complete
leg chains to supported feet. Preserve the original local fingers and measured
grip. Fit both bow limbs with inextensible centreline segments and fixed-length
string portions through the real nocking point. Protect the riser/grip and use
the original recurve profile at rest. Verify the actual string length, limb
centreline lengths, curvature and mesh attachment through draw/release.
This is a constrained geometry model, not measured material/force certification;
no stiffness, laminate or draw-weight measurements exist for the downloaded bow.

Downloaded bow/helmet/arrow meshes remain memory-only through the established
local dressing adapter. The saved native candidate will contain original clean
assets and new motion only, with an explicit adapter for bow deformation.

## Implemented R21 correction

The follow-up to keep the string supersedes the initial removal request.
The existing chest/head sequence is carried through the shot while the hips
turn up to 30 degrees, the pelvis shifts 3.8 cm sideways/1 cm forward and settles
from 4 mm at rest to 3.9 cm at full draw. Both full leg chains are solved back
to the source ankle positions/orientations; knee flexion moves from about
12 degrees to 33/36 degrees. The source chest turn is shared by the hips rather
than adding another turn on top of it. This is a coordinated geometric stance,
not a mass/force balance simulation.

Both complete arm chains are fitted with the existing anatomical wrist profile,
unchanged local fingers and unchanged grip centre. The preparation bow is lowered
and brought forward during nocking, with a matching recovery arc. The original
R20 bow plane was oblique to the draw: its full-draw nock had 32.2 cm of lateral
offset in bow space. R21 turns the bow around the near-round handle and fits
the full bow arm to put the string/draw into the bow plane. This is an explicit
dependent grip-axis alignment change, not a fake string or wrist deformation.
Unloaded axial orientations are separately selected for bow/string clearance.

The actual wood region contains 682 source vertices; the complete review bow
contains 8,586. The fixed grip/riser region has 7,992 vertices at `|z| <= 10 cm`.
The two limbs use their measured neutral centreline profiles, each divided into
120 inextensible segments. Distributed bending grows smoothly outwards from the
fixed handle. The source recurve surfaces are transported with the centreline;
the material, UVs and cross-section width are retained. Separate string portions
are fixed at 0.544434514 m and 0.646063570 m, with actual recurve contact paths.
Each limb's bending parameter is solved for that fixed material string length
through the actual nocking point. Centreline segments are not lengthened to
reach a hand. The recorded full draw is approximately 53.83 cm from the grip,
with upper/lower tip tangent additions of 0.875/0.810 radians. It returns to the
braced shape at release. The tiny permitted negative bend near rest accounts
for fitting roundoff, not string stretch.

The full-draw added curvature is bounded smoothly at about 2.27/2.10 per metre;
the neutral recurve shape remains separate. A laminate, elastic modulus, draw
weight and fatigue limit cannot be inferred from this visual downloaded model.
The implementation checks a feasible inextensible geometric draw and smooth
limb deformation; it is not finite-element structural certification or a measured
reproduction of a particular historical bow.

## Verification and limits

The equipped 32 held poses pass actual evaluated arm/body/cuirass/shoulder/head/
helmet crossing and closed-body containment checks outside the original measured
sewn underlap permissions. Actual bow and string versus body, shield and quiver
crossings are also zero outside the explicitly recorded 12 cm grip/nock regions.
Those grip exclusions do not certify contact within them. This is sampled
coverage; continuous collision, all props/self-contact, all skin strain, other
shooting heights and whole-unit fit remain outside this correction.

The largest measured string-portion length error is `6.8835e-12 m`; the largest
centreline-segment length error is `9.7145e-17 m`. All fixed grip vertices remain
exactly unchanged. The pose loop closes exactly. The known R20 rigid-bow string
stretch is detected separately; an excessive 1.8 m draw is rejected. These
checks establish the implemented geometric constraints, not appearance approval.
Native scene/preservation results are recorded separately in
`saved_scene_audit.json` after reopening.

A review render also caught a display-path error that separate length checks
could not detect: the lower string path was joined in the wrong order, leaving
that half absent from the generated tube. Both halves now have explicit ordered
endpoints, and every solve checks the actual joined top-to-nock-to-bottom path
and its complete length. The corrected complete-string assembly was refitted,
audited and re-rendered. Checking each piece independently is insufficient to
establish the assembled result; inspect the actual rendered string as well.

Initial fitting exposed an almost-straight leg reach cap, a nocking point
incompatible with the old bow orientation, and new arm/gear contacts. The leg
stance was coherently settled by 4 mm rather than stretching the chains. Bow and
both arms were fitted together to the corrected plane and nocking path. Actual
geometry gates were added to both arm candidate selections instead of treating
the nearest source-pose score as clearance. `rejected_nocking_audit.json` retains
one failed intermediate check. Numerical passes remain separate from visual review.

The native saved scene adds `Sentinel_Full_Body_Flex_Bow_R21` and keyed bow
bending/phase adapter properties while retaining every earlier action and all
original geometry/materials/UVs/weights/rest/mounts. Vendor meshes are not saved.
Use `package.py clips` to load the clean scene and dress/bend the review gear in
RAM. The adapter is required to display this bow deformation; it has not been
wired into the production sprite recipe. Runtime/export changes await review.

The five loop views are front, side, close three-quarter, unobstructed arms and
the atlas camera/light/team tint. They use the same source review cadence as
R20: 39 table entries held twice at 40 fps, or 1.95 seconds. This is not a new
Sentinel Archer carrier conversion; that existing 17-phase/129-update cadence
still needs later integration. R21 is pending author visual review. No sprites
were exported and no installation/game launch occurred.

Regenerate sequentially with headless Blender 4.4: `motion.py -- build`,
`audit.py`, `package.py -- build`, `package.py -- fresh`, `package.py -- clips`.
Encode the rendered frames with the bundled Python/Pillow `compose.py`.
The original source files and candidate checkpoints remain immutable.
