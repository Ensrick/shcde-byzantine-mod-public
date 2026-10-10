# R81 rear walking barding remains OPEN

Observed saved walking equipment gate fails at all65 whole/half phases; actual
rear panel intersects weighted hind-leg surfaces below.75m. Shield/chest/horse
and front-armor/leg checks pass. Native source relaxed checks at1/37/73/109 show
zero same-source rear intersections. It is a walking garment problem, not a
reason to alter original fist, arm stance, leg lengths or unit size.

Motion and source preservation still passed:65 fresh saved pose comparisons,
worst matrix error4.36e-7;122 original meshes,132 materials,24 original actions
and40 finger bases. These passes DO NOT override the failed equipment gate.

Trials retained, none promoted:
- Original raw walking scene and failed_rear_contacts:actual65 failures.
- Original-rest compensated trunk skin changed evaluated idle by19.81mm;
  preservation gate stopped it before save (failed_trunk_skin).
- Exact evaluated-surface trunk transfer still fails65 phases:
  hind_surface_trial.json/native local file retained; no cloth solve claim.
- Actual shared R59 fitted walking cloth transfer stopped because source horse
  differs by1.5347mm at phase0, above original20micron gate. No threshold changed
  or foreign armor installed. Resolve actual registered gait and source binding
  before attempting a compatible native cloth reuse or new walking cloth solve.

Current request is a preview, so render_wip.py/compose_wip.py produce labelled
full action diagnostic media only. Their receipts explicitly retain the failed
rear-armor state. finish.py and render_native.py remain gated/unrun. Source and
all failed scenes remain immutable. Do not export/install or call this a final
completed action. Human movement/appearance verdict remains pending. Reviewer:
Sol self-audit,2026-10-10; no independent review or interactive playback claimed.
