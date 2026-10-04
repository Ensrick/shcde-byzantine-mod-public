# Sentinel alert right-arm correction R34

Author rejected R33: "His right arm is twisted with the palm up". The source
R33 scene and its 175 actions are frozen; add one separate corrected alert idle.
The eight-second scan, breathing, stance, left bow carry and all original finger
local poses remain protected. Accepted shot actions and equipment stay unchanged.

Zero calibrated wrist swing in R33 missed the palm-facing error. Its measured
finger-base palm normal pointed mostly outward and partly upward. Front/side
close-ups independently show the author-reported bad facing. Turning only the
distal forearm 180 degrees reversed the hand but visibly wound the sleeve.

The correction changes the upper-arm/forearm bend-plane branch together. The
alternate branch is 39.19 degrees from the original R6 upper-arm frame, compared
with 167.46 degrees for the rejected branch; those are orientation guides, not
anatomical certification. It keeps the elbow/wrist targets while making the palm
face inward. A four-degree outward shoulder adjustment clears the actual sleeve
against armor (unadjusted 17 sampled contacts, 2 degrees 3, 4 degrees zero). Hand
position shifts about 3cm; wrist/finger local poses remain unchanged. Scoped
helpers select the right branch only for this new action and do not change the
shared limb solver or claim a universal hinge sign.

Palm facing is measured from the actual index/pinky first finger bone origins
and wrist, with the cross-product sign checked against close rendered hand views.
The corrected palm points inward (toward the body's +X in the chest frame) and
slightly down. The regression gate requires inward dot >0.9 and world-up dot
<0.15 across every saved native sample; these are pose-specific acceptance
criteria, not medical joint limits. Real armor/quiver surfaces remain separate
from this facing measurement.

Reproduce with headless Blender 4.4: `r34.py -- proof` preserves distal-only
trials, `-- arm_proof` compares both whole-arm branches, `-- choose` fits clearance
and inspects scan extremes, `-- build` saves the compressed new action.
`review.py -- fresh`, `-- scope`, `-- audit`, and `-- clips` check native assets,
all 241 source/candidate frames, dressed geometry/palm facing, and six complete
15fps camera sequences. `hands.py` makes identical-camera native before/after
views; `diagnostic.py` exposes the entire right arm by hiding back gear for that
render only. `compose.py` encodes/decodes the complete 8.07s preview loops.

Preservation includes all 175 old actions, rest rig, meshes, UVs, weights,
materials and native mounts. Source/candidate scope comparison allows only right
upperarm/lowerarm local matrices to change; all other bone worlds outside that
arm and all hand/finger local matrices are checked. Vendor bow is loaded only in
RAM with the accepted R29 recipe. No geometry or material edits are authorized.

Complete decoded static pixel review is separate from numeric checks. Do not
claim GIF playback or game testing. Continuous collision, cloth/balance, all
straps, sprite/carrier export and installation are outside coverage. R33 remains
rejected for palm direction; R34 requires the author's review.

Final native receipt: 241/241 samples pass the selected dressed-contact and
palm-facing criteria, with zero selected unwanted arm/body, arm/quiver and
bow/string pairs. All 175 old actions are preserved. Protected world matrices
differ by at most 2.51e-6, hand/finger local matrices by at most 8.72e-7;
right hand moves 3.04cm and elbow 1.40cm. Loop closure error is zero and the
largest native rotation step is 0.702 degrees. Six complete 15fps sequences,
native hand before/after and unobstructed right-arm pixels were inspected.
The source-bound workflow check passes; human approval remains pending.
