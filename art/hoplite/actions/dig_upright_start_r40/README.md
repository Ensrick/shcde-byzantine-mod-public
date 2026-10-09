# R40 upright starting stance

The author rejects the R39 starting stance as an "air sit" and requests that
the Hoplite stand more straight. This round changes ONE initial pose only.
R39's shove pose is not a compatible endpoint for this new start; no connecting
motion or complete dig/fill acceptance is claimed.

The pelvis moves 8 cm up and about 22 cm toward the fixed feet. The torso's
longitudinal axis changes from 45.64 to 23.64 degrees from vertical. Right knee
flexion changes from 41.15 to 24.27 degrees; left knee flexion changes from 39.10
to 45.86 degrees. The left leg supports the wider stance. Both exact sole
transforms, original leg lengths and forward knee bend sides are preserved.
This is not a claim that both knees became straighter.

The upper body, arms, hands, original fingers and shovel share one rigid
transform. Both complete M36 hand/shovel matrices and shaft stations remain
unchanged, including LEFT underhand and RIGHT overhand. No wrist or elbow fit is
applied to the chosen pose, and no source anatomy limit changes. The shield keeps
the same spine mount. Original meshes, rest rig, UVs and weights are unchanged.

The coupled movement also changes the shovel: its shaft becomes 26.29 degrees
above ground and its lowest blade point rises to 55.75 cm. That higher, shallower
shovel remains a review concern. Preserved bounded trials to retain a lower,
steeper shovel failed the original arm limits; they are not proof that every
alternative placement is infeasible. Do not describe this as a final digging hold.

Canonical scene: `out/upright_start.blend`; build receipt `out/build_start_c.json`.
Reopened native checks: `out/saved_start_checks_r2.json`. This is a same-agent
second pass, not an independent review. Physical caps, original assets, exact
contacts/soles, rigid upper body, back-shield mount, original leg lengths and
forward knee sides pass. Actual selected arms/sleeves clear the shield, as does
shield/cuirass. LEFT coat geometry remains refused: nine new distal skin faces
versus p14, zero new versus the existing M36 seed. No geometry waiver or author
acceptance is recorded.

Root opened the native production front/back/left/right board and front-right
view. `out/upright_start_4view.png` copies native pixels without scaling or
warping. `out/side_comparison.png` compares matching cameras, focus and ground
context, with the old start rerendered through the same recipe. Source hashes and native image hashes remain in
the render and board manifests. Author starting-pose verdict pending; U-HOP-02
open. No shared accepted body bank, sprites, export, install, game or desktop work.

Failed A/B/D fitting receipts and the first saved checker are retained. The
first checker incorrectly included toe descendants in its rigid upper-body
selection; r2 uses pelvis plus the actual spine subtree and checks legs separately.
Hip/ankle clinical cones and weighted-skin strain are not certified by these
scoped upper-body and leg-length/forward-knee checks.
