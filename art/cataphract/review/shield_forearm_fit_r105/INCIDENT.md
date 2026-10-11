# R105 shield forearm fitting correction

Author report, 2026-10-11: "The shield isn't properly resting on the forearm,
it's twisted so that the bottom of the shield is stabbing the horse in the
head." The author rejects stopping at a collision diagnostic as progress toward
finishing the animations. R103/R104 diagnostic candidates were never installed;
their committed evidence and verified backups are retained unmodified.

Contract: fit the teardrop shield to the actual left forearm, with appropriate
board orientation and palm/strap relationship; keep its lower point clear of
the horse through preparation, attack and recovery. Preserve original fists,
rider/horse motion, anatomy, outfit, UVs, shield art, and cloak/plume physics.
Make a separate candidate and inspect complete native actions from several
angles before presenting it. Source approvals remain historical; the corrected
attachment requires the author's visual verdict. No runtime or game writes.

Reproduced baseline: R103 medium thrust and R104 downward lance preserve the
actor but place all nine teardrop patterns into horse-head/tack contact. Their
R100 local mounts came from the R77 walking scene. Exact geometry preservation
proved faithful copying, not suitable fit on these different actions. The
earliest unresolved stage is the physical attachment frame/handle placement.
The failed checks omitted positive forearm/grip fitting as an acceptance gate.

Investigation: identify actual board front/back, long axis, handle and forearm
axes at fixed action phases. Fit rigid equipment around the preserved arm;
do not rotate fingers or loosen arm guards to satisfy an equipment target.
Native full-action contact checks and actual multi-angle images must both pass
before recording a proposed correction. Check failure evidence remains retained.

State: separate downward C and forward D corrections pass saved native
numerical checks. Full-action visual review is being completed; author
acceptance remains pending. No original approved source is replaced.

Read-only probe failure retained in `_work/attachment_probe.log/.err` and
`probe_failed_01.py`: original glove indices were incorrectly used on a masked
evaluated mesh. Probe corrected to use actual evaluated vertex groups with a
nonempty selection/count assertion. The inherited runner also had `-Tail20`
instead of `-Tail 20`, which obscured that failure; fixed in this owned runner.
Both review guides reread before correction. No scene was saved by the failure.

Trial A visually rejected by self-review: forearm/board axes corrected, but
the original shallow rear straps put the intact glove through the board.
All eight native views and the separate trial remain retained. Trial B moves
the board outward 100mm and extends only its original rear-strap depth away
from retained board feet, keeping the rear grip at the unedited fist. Original
shield paint/board/UV, original rider and cloth remain unchanged. This is a
specific measured attachment correction, not a new wrist pose. Both review
guides reread before this correction.

Trial B complete 201-phase check preserves native body/motion exactly, but
reports 12 glove/board triangle pairs per phase and brief rein/board contact.
Original fist grip-target error stays below 0.001mm. Rear straps contact the
glove and the full scale outfit's bracer geometry (stored in the boots mesh),
so those intentional support contacts remain separately reported. Trial B is
not promoted. Inspect bounded 100..160mm board-clearance trials against actual
native surfaces and keep the rear grip target fixed. No joint correction.

Trial C: bounded 100/120/140/160mm physical board-clearance probes identify
160mm as the first tested offset clear at all selected phases. The original
rear grip stays fixed; only appended shield-board fitting/rear loop depth is
changed. Fresh saved downward evaluation at201 phases reports zero hard-board,
rim or paint crossings against all33 native visible actor/equipment surfaces.
Native actor/weapon/cloth signatures match the exact original source at every
phase. The same C fit on forward thrust clears the rider/horse but crosses the
loose rein at27 part/phase rows,16..23.5; that intermediate is retained.

Separate forward D tack correction uses the already implemented R79 route:
only the shield-side middle rein span, tapered130mm local displacement,
native surface binding renewed at original frame0. Preliminary eleven-phase
probe passes, then the fresh saved complete201-phase check passes board/rim/
paint and moved-rein/body clearance. Opposite rein and four endpoint rings at
each attachment match the original evaluated coordinates exactly; both
skeletons and all other original visible surfaces/weapon/cloth remain exact.
Original mesh/shader hashes are unchanged except the declared rein span.
The measured grip-target error stays below0.001mm for both actions.

The extended rear loops have intended glove/bracer support intersections.
Those contacts remain reported, not silently excluded from visual review.
The160mm stand-off and support-loop shape are a proposed fit requiring the
author's actual verdict; no numeric check supplies that verdict. Only the
representative white-chevron teardrop is assembled here, not the full catalog.
Source approvals, original motion, runtime/install state and all other chats'
work remain separate. Recorded source/coverage gaps stay open.
