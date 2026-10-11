# R31 waist-to-skirt connection

Author report: “Becauase the belted area around the midsection is stiff, it's stil
causing the leg armor to jut out when he takes a step. That's the only real issue
I see though.” Preserve the improved remaining R30 model. This is scoped negative
review of the moving waist/upper skirt, not rejection of its donor arms or a new
approval of hidden cloth, other actions or game sprites.

Exact retained source: `C:/CodexArtBackups/lord-varangian/donor_arms_r30/combined_v1/Lord_R30_Shared_Waist.blend`,
SHA256 `160c5b9091d635220dd4a083d9d814893135f908f6470d825298af1da4d45f08`.
Recipes/evidence committed at `d38da62c03`; usage attribution follow-up
`d381b45069`. Full failed-fit review media and receipt remain in Downloads and
the immutable R30 backup folder. No runtime export/install took place.

R30 blended belt/padding/lower torso to one almost constant torso-derived band,
while preserving R29 skirt skin exactly. R29 made the skirt mount lumbar-rigid
above 0.87m, blending original skin from 0.80m. The failed assumption is that
some internal belt motion plus exact protected lower articulation is sufficient
for natural moving garment assembly. They are preservation diagnostics only.
Measure the neighboring join and compare actual stride extremes before selecting
the corrective skin. Do not assume the author's cause is already proved.

Allowed: narrowly declared waist/upper-skirt attachment skin and, if demonstrated
necessary, pose-dependent local correction that keeps original Basis dimensions.
Protected: original raw geometry/UV/topology/materials and skirt scale; original
body/actions/rig/closed fists/mace; all new
donor-arm geometry and fitted support; head, legs, boots and bracers. Do not shrink
the skirt or globally suppress thigh influence to reduce collision counts.

Measured scope correction: the initial local requirement to freeze every lower
skirt vertex was stricter than the author's requirement, and proves incompatible
with correcting the observed flare. Native source vertex1676 (rawZ0.60494m)
has 85.45% right-thigh influence and travels223.66mm forward relative to the
lumbar frame during the stride; matching trim1129 travels245.47mm. Both were
inside that frozen subset. A field correction solely above0.80m cannot change
those points. Retain the initial frozen probes as failed controls. A subsequent
candidate may explicitly remap a source-UV-defined front sector and its trim,
holding all other lower vertices exactly and retaining useful front leg response.
Declare its exact IDs and retained response, check the complete walk and reject
the old blanket15% thigh cap or any size/geometry reduction. Do not call this
exception unchanged lower motion or human-authored original skirt skin.

Acceptance: natural belt/padding response to hips, without renewed front fold or
flaring leg armor, in a complete carry walk from consistent quarter/side/rear
cameras. All remaining protected original field/motion checks remain mandatory. New checks
must expose the actual R30 attachment discrepancy and reject destructive size or
leg-follow suppression. Candidate self-review is separate from author acceptance.
Cape fitting and other actions remain open. Headless Blender only.
