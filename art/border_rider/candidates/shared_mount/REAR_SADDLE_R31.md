# Border Rider R31 - rear straps connected to saddle

2026-10-01. Author liked R30 and requested: "connect the ones on the hindquarters
to the saddle". This accepts continuation of that fitting, not unreviewed gaits.
R31 appearance review pending; not installed.

R30 (`77f5087`) remains immutable. Add two 38 mm-wide, 4 mm-thick leather
extensions from its actual evaluated rear-strap end rings to the rear upper
corners of the existing R11 leather saddle flaps. The saddle, blanket, horse,
rider, bridle, reins, colors and R28 rest animation remain unchanged. The new
object is `BR_R31_Rear_Saddle_Connections`, using R30's leather material.

`rear_saddle_r31.build()` records the four vertices at each end ring while R30
builds its strap; no guessed vertex numbers are copied between builds. Saddle
anchors come from nonempty actual `R11_role` 5/6 flap regions: highest local
Z, then rearmost local Y. Each anchor averages the thickness pair at that corner.
The receipt stores both local anchors and their roles. These are attachments to
the saddle's leather panels, not points selected on the horse's skin.

After applying each existing mounted pose, evaluate the actual R30 harness and
the current saddle world transform. Rebuild the two connectors between them.
Middle samples are pushed outside the nearest blanket/horse surface where
needed; terminal overlap with strap and leather flap intentionally conceals
the seams. This is an attachment fitting recipe, not cloth/strap physics.

Fresh headless assembly verified 32 idle samples for both joins and evaluated
saddle tracking; maximum endpoint join gap is zero at stored floating-point
precision. Forty-two original mesh geometry/topology/weight/UV fingerprints
and the R30 harness fingerprint remain unchanged. Four matched close Cycles
angles and additional phases 12/24 were inspected. Both sides visibly connect
across the blanket into the existing leather flap; rear view also inspected.
Numerical endpoint agreement does not certify penetration, strap strain or a
natural attachment across every action. Continuous collision checks, halfway
phases, walk/run/death coverage, physical dynamics and atlas integration remain
open. Existing R30 rein limitations remain open.

Reproduce headlessly with the existing runner, uniform-scale source blend and
`render_rear_saddle_r31.py`; then run `compose_rear_saddle_r31.py` with Pillow.
Outputs: `art/border_rider/review/rear_saddle_r31/`. The private source assembly
is never saved/distributed. Source SHA guards reject changes to frozen inputs.
Only this standalone candidate imports the R31 additions; production is untouched.
