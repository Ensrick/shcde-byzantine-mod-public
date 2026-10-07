# R17: A Larger Mount For The Knight

Author, 2026-10-06: "Ok good, another little issue, the Knight is too big on
horseback. I think we should increase the size of the horse to fit him on it."

Preserve the R16 cross-cleanup source (commit `9d138d8b`, packed scene SHA-256
`53631b12ea8d1108057f1a9f2fbe2e7b3c76d7a892651c23db53beed191d1992`).
"Ok good" approves the shown static material cleanup, not the entire mounted
assembly, gait or deployment. The new correction concerns mount/rider proportions.

1. Enlarge the actual horse, together with dependent barding, saddle and tack.
2. Keep the knight's size, new cloth textures, cross layout, hand grips and upper
   pose unchanged; relocate his seated assembly only as the larger saddle requires.
3. Inspect actual ground, seat, boot/stirrup and garment/tack relationships before
   sharing matched multi-angle Cycles and native-density previews.

Do not stretch the horse differently along each axis, inflate the skirt, shrink
the rider, regenerate imagery or change the shared horse used by other units.
The amount of enlargement is an agent-chosen candidate, not an author-approved
percentage. Keep the packed source and all rejected trials intact for rollback.
Static modeling only: no new motion, atlas rebuild, game launch or installation.

Dependent fit found by the first 15 percent trial: preserving the original leg
placement increased leg/horse crossings from 31 to 123 and leg/front-barding
crossings from 79 to 431; boots sat 106/113 mm above the enlarged irons. Adjust
only the seated upper/lower leg rotations and preserve each foot's original world
orientation to place the boots at the actual stirrup floors. Upper body, hands,
fingers and rest matrices remain protected. This explicitly expands the candidate
to dependent leg fitting; it is not permission to reshape the skirt or the rider.

Trial B exposed a second dependency: wider legs dragged the weighted skirt to
1.080 m and introduced 34 mail/leg and 114 cloth-layer crossings. Preserve the
R15 evaluated skirt translated with the seated root using a reversible static
shape-key compensation, with unchanged mesh Basis, weights and materials. It
leaves every non-skirt vertex untouched. Trial C's exact surface preservation
still introduced 61 outer-cloth/leg crossings. Trial D keeps the garment's width
and depth, lifting only the side hems by at most 160 mm with a smooth monotone
height map. It does not flare the skirt. Fresh-open contact checks must reject
the introduced cloth/leg and cloth-layer crossings, not just protect the Basis.
This is reversible one-pose fitting, not a moving-cloth bake.

Trial D's analytic hem lift left 35 outer/leg and two mail/leg crossings.
Change method for trial E: bounded local forward displacement with actual
segment/triangle rejection on both cloth/leg and cloth-layer pairs. Retain the
protected garment width and mesh Basis; require zero introduced garment/leg and
layer crossings, maximum depth movement 100 mm, and no non-skirt edits. Retain
the inherited upper mail/tunic overlap as a separately disclosed failure.
