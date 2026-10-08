# R114: relaxed idle with one or two javelins

One reviewable change: surplus spares are hidden as ammunition decreases.
Source is approved R105 corrected grasp/relaxed idle, exact source hash
`445483a3917b9eabe138b2f4b478856f5d9244625dab9785c9f9219bb228046e`.
No finger, joint, grip, shield, model or material edits. Original motion and
6.5-second duration remain unchanged; source provenance is preserved in
R105 and its R37 relaxed-stand source records, not a new donor animation.

Build both separate scenes from R105. Hide C for count2, B+C for count1.
Independently reopen source/candidates; compare original active curves,
original action-name inventory, model/material data and 1,249 full poses.
Inactive archive curves are not all rehashed; no new anatomy/physics test.
Check actual visibility after evaluation, not merely static object flags.
Original prop actions are preserved before isolation if animation exists.

Saved checks passed for both candidates:20 original active actions,629 original
action names,84 meshes and87 materials;1,249 exact bone/mesh matrix samples
per candidate. R105's spare objects have no active action, drivers or NLA, so
their static render visibility is sufficient on this source. This differs from
the throw source, which has animated visibility: R112's static-flag trial failed
there. Never infer this from object names; inspect actual channels and sample
the complete saved action after evaluation. No inactive archive-curve rehash or
new grasp/contact/physics certification is implied by this preservation pass.

Render the complete 78 phases of each count from front-quarter and throwing-arm
side using the frozen approved R105 cameras and production sprite lighting.
Show matched side-by-side counts; inspect every phase before sealing review.
Native count transitions, complete alert/gait/death coverage, rig migration,
sprite export, deployment and game acceptance remain separate unfinished work.
