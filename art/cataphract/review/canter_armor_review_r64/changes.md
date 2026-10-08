# R64 scope and review contract

Author request: “Ok, do it”, following the proposed canter armor check. R63 walking approval remains intact; this is one canter review, not a whole-unit approval or a runtime change.

| Requirement | Evidence / state |
|---|---|
| Retain the earlier upper attachment and hanging rear panels | Original R53 canter and R50 walk both have 1,782 free rear vertices. Preserve the canter's own sewn topology and solve; never copy the walking cache. |
| Retain approved canter body, rider, cape and plume | Separate R54-derived scene; both rigs and 37 other visible surfaces compared at 129 integer samples. Original source hash must remain unchanged. |
| Correct demonstrated head armor overlap | Baseline completed head surface has 23,441 contained point observations over 33 samples, up to 22.926 mm. Bounded local rest-normal fitting field, original mesh/UVs/bone weights intact. Fresh completed checks and appearance review required. |
| Preserve failed trials and disclose check boundaries | Factor 1.05 results archived in `attempt_105/`; integer containment clear but four head/horse triangle pairs at frame 26.5. Refine only this field, within the original 40 mm bound. |
| Do not silently change previously approved rear motion | Additional half-frame diagnostic found 84 rear/leg triangle pairs at phases 4.5 and 6.5. Compare against original source. These phases lie between its 40 fps samples; no claim of continuously collision-free motion. Any future interpolated export requires this to be resolved. |
| Complete visual action | Full 128-frame / 3.2-second cloth period, four repeats of the 32-frame / 0.8-second canter, rendered from quarter, side and rear at 20 fps. Inspect complete timelines and head detail. |
| Approval and deployment | New candidate author review pending. No game, sprite export, installation, other actions or variant certification. |

## Self-audit

This is an offline, single-agent audit, not independent review. The failed head fitting input came from an unapproved R57 trial; only its hash-protected local offset field is used, with fresh saved-surface checks. No R57 body armor or action is promoted. Original R54 is preserved, and each trial remains separately identifiable by hash. Numerical checks do not certify visual quality. The completed preview is the author's next review artifact.

The initial integer test missed residual head triangle crossings between vertices/frames. The process now additionally checks actual rendered head/horse triangle pairs at half frames and retains those results separately from sprite-sample containment. That additional diagnostic also exposed an existing rear interpolation limitation; preserve this finding rather than changing tolerances or declaring all geometry clear.
