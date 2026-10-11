# Cataphract R94: four full scale actions

PROPOSED native 3D review. No sprite export or game installation.

The author approved the shown R93 steel/gilded medium lance and asked for the
next four scale-mail actions together. This batch contains the downward lance,
two-blow mace, ordinary death and arrow death, each in steel and gilded finishes.
Matching full scale horse/rider armor comes from approved R91; gilding follows
approved R92. Original source files are immutable and hash-verified.

## Motion and fitting

- Downward lance: complete approved R67 action, 100 frames at 40 fps (2.5 s),
  adapted earlier from the approved Border Rider R118 action.
- Mace: complete approved R79/R58 two-blow action, 72 frames at 40 fps (1.8 s).
  Its declared loose rein reroute is retained.
- Both deaths: approved R72 full fall, corrected R69 lance drop, common shield
  release/settle, late rider blood pool and R70 horse arrow. Ordinary death hides
  the arrow; arrow death is derived from that exact saved ordinary candidate by
  restoring only the source arrow visibility, retaining its attachment/timing. 193 source samples,
  with the final fallen hold preserved. The death rig and shield release are
  untouched, rather than replacing them with a stationary carry pose.

The imported full scale sleeve follows the rig's existing calibrated forearm
Twist deform route, using the same rest-space blend proven in R93. No fingers,
hand shapes, wrist controls, right-arm motion or weapon grip are changed. The
accepted coupled left carry is used for attacks. Original death left-arm motion
is preserved; this is a separate action-specific review, not a certification of
all source anatomy. Cape/plume are the approved action's existing cached secondary
motion, transferred to the current helmet and sewn cape roots. No new physics
solve is claimed; source solver provenance stays in the original receipts.

## Reproduce

Run headlessly from the repository root:

```powershell
& art/cataphract/review/scale_actions_r94/run.ps1 -Stage reference
foreach ($action in 'downward','mace','death','arrow') {
  & art/cataphract/review/scale_actions_r94/run.ps1 -Stage build -Gait $action
  & art/cataphract/review/scale_actions_r94/run.ps1 -Stage check -Gait $action
  & art/cataphract/review/scale_actions_r94/run.ps1 -Stage render -Gait $action
}
# With Pillow and imageio-ffmpeg available:
py -3 art/cataphract/review/scale_actions_r94/compose.py
```

The runner refuses an existing log tag and build refuses an existing candidate.
Preserve prior work before another attempt. All work stays offline and uses
isolated Blender preferences and a bounded CPU budget (one core for fitting/checks, two for GPU rendering).

Inspect complete decoded-frame sheets and all opposite-view phases before
recording self-review. The native rest-pose elbow-height flag is retained for raised attacks and
recorded separately; it is not a reason to replace approved attack motion.
Numerical checks cover saved integer poses, actual sampled
triangle surfaces and source fidelity; they do not prove continuous clearance,
containment, physical anatomy or game readiness. Review gold/steel full clips,
entry/recovery and final fallen geometry separately. Source and candidate backups
are verified under C:/CodexArtBackups/cataphract/scale_actions_r94.

Shown loadout: darker Black horse and white-floral small round shield.
Other shields, horse coats, variant selection, sprites and game acceptance remain
separate. R93 approval is limited to the shown medium lance; these four new scale
combinations require the author's verdict.

## Sampled observations

The two attacks have zero reported weapon/shield crossings against the listed
new rider surfaces. Ordinary death clears the new rider and cape/shield checks.
At source frame19 the falling lance has56 broad triangle-overlap pairs with the
original horse neck armor; both geometry and trajectory are unchanged from R72.
This is recorded separately from the rider fit and is not a continuous collision
claim. See the per-action checks and source approval scope.

The initial death check failed because a standing-rest chest envelope was applied
to a fallen body. The unchanged R72 source reproduces that failure. See
[INCIDENT.md](INCIDENT.md) and `rest_scope_regression.json` for the preserved
failure and corrected check scope; actual native-control, geometry and motion
fidelity checks remain enabled throughout the fall.
