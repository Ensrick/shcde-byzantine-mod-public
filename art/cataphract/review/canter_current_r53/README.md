# R53: canter on the current Cataphract

The author accepted the shown R52 flexible walking cape/plume (“Excellent, next!”).
The next action is the faster ordinary Knight movement: registered canter. Keep
R48 resting idle and R52 walking unchanged. This is a separate offline candidate.

The appearance/root fitting source is R43's current corrected original fists,
shield forearm carry, Varangian torso/limbs, mace, small-round white flower shield
and Black horse. The same R50 deep team shader edits and effective material-slot
restoration reproduce R52's displayed materials. No old equipped rider animation
is copied over the corrected arms. Appearance preservation is checked against the
approved R52 assembly, not inferred just from the builder name.

The motion source is `Kenchoo_Proof_Canter_Registered` in the existing local horse
proof. The donor uses the same inspected 50-bone rest hierarchy. This project's
canter is derived from the Quaternius CC0 gallop with retimed foot contacts; it
is not an original library canter or a humanoid riding clip. The inherited R49
connected seat/torso/neck stabilization carries the original limb/hand bases.
The ordinary movement carrier cycle remains 32 updates / 0.8 seconds at 40 Hz.
Runtime speed and the carrier tables are not changed by this review.

Native physics is rebuilt for this action: the accepted walking cache cannot be
used as proof that cantering legs clear the armor. Capture all canter phases,
fit genuine sewn barding attachment regions outside the animated horse, and
simulate heavy front/rear armor. Temporary cape/plume carry targets in that armor
stage are not the final secondary motion. A second native pass uses R52's flexible
cape/plume parameters over a 128-frame changing headwind; all collisions remain
enabled as appropriate. Raw captures, explicit seam closure and temporal filtering
remain separate. No post-bake collision pushout or independent wrist translation.

Final review will show the whole horse from fixed side and quarter cameras over
the complete longer cloth loop. Inspect every rendered phase, the native arm guard,
barding/leg triangle contacts and reopened saved animation. Numeric checks are
not visual approval; other loadouts/actions and runtime/export remain pending.

Large outputs: `D:/CodexScratch/shcde-byzantine-mod/cataphract/canter_current_r53`.
Status: PROPOSED canter preview; author review pending. No sprites or game changes.

## Reproduce and review

Run `./art/cataphract/review/canter_current_r53/reproduce.ps1` from this checkout.
It uses Blender 4.4 headlessly through the existing hidden/BelowNormal/two-thread
wrapper, one Blender process at a time. `-PythonPath` and `-BlenderPath` allow
local runtime paths. It requires the locally recorded R43 actor, registered horse
proof, R49 driver and R52 appearance checkpoint; it does not fetch missing assets.
Large scenes/captures/frames go to the documented D: scratch directory. Inspect
all views after numerical checks; the script cannot grant author approval.

Armor: new native canter capture and input fitting; two-cut sewn crown refinement,
explicit sewn-panel triangles, outward shell thickness and shape-preserving
render subdivision. Heavy armor damping 30 and air drag 3 keep bending 80 and
nominal mass 7.5 kg. Read `SEWN_PANEL_LESSON.md` for failed trials and why polygon
clearance alone was misleading. Final front/rear raw seams 23.96/25.63 mm are
below the unchanged 60 mm closure limit. All 33 rendered armor samples have zero
contacts against the actual 4,482 selected leg vertices / 7,838 leg triangles.

Secondary motion: `secondary/README.md` records the separate cape/plume native
captures, selected physical wind cycle, filtering and shared wind-phase alignment.
Original R48 idle and R52 walking are unchanged. All current visible appearance
signatures match R52: effective shaders, static meshes and original UV coverage,
with documented UV-loop-array changes for armor triangulation/refinement.

Final review files under the scratch `secondary/review` directory:
- `side_soft_r53.gif`: full horse, side.
- `quarter_soft_r53.gif`: full horse, quarter.
- `plume_close_soft_r53.gif`: tighter side profile of the helmet/plume.
- `timeline_side.jpg`, `timeline_quarter.jpg`, `timeline_plume_close.jpg`: every
  displayed sample, with time/frame labels for visual inspection.

The actual animated scene is `secondary/Cataphract_Canter_R53_Preview.blend`;
`secondary/preview_scene.json` records its hash and render pose/guard evidence.
`secondary/reopen_check.json` verifies all 129 saved cloth samples and native arm
guards. Review covers mace/small-round floral shield/Black horse only. Other
loadouts, carrier/export timing, runtime speed and deployment remain pending.
