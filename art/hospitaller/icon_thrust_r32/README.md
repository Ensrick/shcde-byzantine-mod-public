# Full-Arm Thrust Extension R32

2026-10-15, X-ORDERS-03. Author rejects R31: "No, he stops stabbing at the end,
his arm doesn't extend to thrust"; "The angle of the elbow is obvious, his arm
doesn't stretch out to stab"; "His elbow awkwardly goes out to the side too."
All three corrections apply. R31 native0246d8ca, commitbb7172c699, source/media
and numeric receipts are preserved, not relabelled as approved.

## Failure And Changed Approach

R31's real saved elbow at153 is111.24 degrees flexed. Its hand moved forward
largely with the body while remaining close to the shoulder. Zero sideways hand
drift did not prove an extending thrust. The previous raw-wrist freeze also
over-constrained weapon orientation; the author's instruction was to keep the
grip unchanged, not immobilize the wrist during all animation.

Reopened the original Icon R94 side sequence across preparation, contact and
recovery. It actually unfolds its arm; R31 is not a faithful transfer of that
coordination. The source is locally adapted from Quaternius CC0 Punch_Cross,
not untouched fencing mocap or a quality guarantee. Source authority/provenance
remains R29/R30. No new donor geometry, material or outfit is introduced.

New contract: unfold the native elbow, increase shoulder-to-hand reach, keep
the elbow lower and near the right side, preserve the sword-to-fist attachment
and closed fingers. Normal wrist rotation is now authored inside the SAME
35-degree bend/75-degree raw twist limits; every other native bound remains
unchanged. guard.py removes only the extra frozen RightHand pose from R17's
fixed set. It does not change the rest calibration, constraints or ROM profile.

## Method And Boundaries

The shoulder-relative contact pose reaches the fixed-length arm's28-degree
bend distance at153, with hand10cm outward/10cm above the shoulder in this scene.
These are local action targets, not universal clinical limits. Source hips,
torso, step, left shield and timing are retained. The final trajectory uses
checked native windup/contact/return poses and an anatomically calibrated elbow
arc; it does not independently solve a redundant arm at every frame.

Forearm/wrist candidates are prefiltered algebraically, then the selected whole
pose must pass the original full native guard. Wrist aim is a SOFT target:
actual hand-axis bend is bounded34.8 degrees and raw wrist twist74.8, inside
the original35/75 profile. It is not permissible to change the physical grasp
or silently widen native limits to match a blade direction. The lower forward
blade aim is adapted rather than claiming exact Icon blade fidelity.

## Retained Trials

- Initial syntax preflight failed before opening a scene; console preserved.
- First Cartesian target trial fails original wrist bounds at145. Linear hand
  interpolation shortened reach before extending. No candidate was saved.
- Radial target trial avoids shortening, but an over-conservative wrist rule
  confused rest-bone offset with animation bend; weapon aim misses by about40
  degrees. No candidate promoted. Replaced with the guard's actual hand-axis cone.
- Pole0 trial extends correctly but approaches original upper twist75 and cannot
  align the lower blade target closely within native wrist/forearm limits.
- body_d fcde5b3e: actual full action reaches28 degrees, reach ratio0.97066,
  elbow0.18993 below hand and0.14093 outward from shoulder. Scoped actual equipment/
  upper-forearm torso contacts0 and original assets preserved. However, actual
  half-frame rotation jumps30.673 degrees: FAIL, not an acceptable animation.
- The discrete forearm selection jumped15 degrees in a single quarter key at
 146.5. Revised selection bounds turn changes to12 degrees/frame and authors
  wrist control changes at20 degrees/frame. These temporal targets do not replace
  the unchanged15-degree saved half-frame audit or native anatomical checks.

Body_e a7ad9df2 caps those local steps but still FAILS26.694 degrees/half-frame.
Saved native diagnostic locates a26.578-degree quarter-step at177 RightForeArm,
where a redundant fit snapped back to the original pose, plus a fast upper-arm
region around147. These are actual saved controls, not speculative cloth faults.

Body_f replaces the potentially near-parallel world-space elbow guide with
parallel transport of the original elbow plane to the new reach axis, then a
smooth angular transition to a fixed low/outward pole. A source-pose recovery
cost and original forearm-turn candidate restore the actual source pose gradually,
not only at the last frame. Existing native limits and saved-motion gates remain
unchanged. Temporal wrist shaping is authored native FK and rechecked, not output
geometry filtering or a substitute for actual contact evidence.

Body_f 4d2e1b09 still FAILS:68.533 degrees/half-frame and127 blade/body triangle
pairs at169.5. Its valid single contact pose is not a valid complete action.
Per-frame redundant fitting is therefore stopped, not repeatedly nudged.

Body_g changes the method: native upper-arm and wrist SLERP, separately
interpolated signed elbow flex/forearm turn in the original calibrated hinge.
The source windup141 moves continuously to the checked contact153, returns to
windup177, then original ready193. Whole original body and step remain unchanged.
Every quarter-frame pose must pass the original guard before keying; actual
saved surfaces, fractional speed, protected controls and complete six-view
motion are checked separately. No result is inferred from the valid endpoint.

The actual original R31 elbow failure is the RED baseline; preserved D/E/F are
real continuity failures. No game/session changes, cloth bake, sprites, runtime,
install, desktop or Downloads outputs. Known ankle target, common-ready joins,
wider bank and game acceptance remain open.

G4fcd87b6 clears actual scoped contacts and9.427 degrees/half-frame, but front
and right chronological renders REJECT its downward blade and intermediate
wide elbow. Endpoint reach alone missed these failures. The saved actual peak
grip's blade/hand-axis angle is81.954 degrees. A minimum blade-align rotation
followed by wrist clamping did not search the available roll around the blade;
it was not a general feasible-hand-orientation solver.

endpoint.py searches that roll with the original physical sword/fist transform,
native wrist cone/turn and forearm/shoulder bounds. A28-degree elbow with hand
0.6 above shoulder gives an exact forward/down20-degree blade, not the earlier
steep downward miss. H3d24d876 reaches it, but sinusoidal downward steering still
leaves0.465 outward excursion,15.489-degree half-step and late forearm/torso
contacts. It is retained as FAILED, not presented as corrected.

I retains that checked contact, removes the sinusoidal steering, and explicitly
caps the actual shoulder-relative outward elbow direction during the stroke.
The upper-arm twist remains the same bounded interpolation; the calibrated
native hinge supplies the lower arm and the original grasp stays rigid. The
final ready recovery uses the prior clear trajectory. Actual saved motion and
all rendered phases must still pass their separate scopes before review.

Ie1b143aa has zero sampled contacts and the intended reach, blade aim and0.300
outward cap, but FAILS30.680 degrees/half-frame. Projecting a nearly sideways
arm direction onto a narrower cone makes its remaining direction turn too fast.
J instead authors the direction through a downward waypoint using two finite
spherical arcs; it does not clamp a near-singular projected direction. Native
upper-arm twist, calibrated elbow flex and forearm turn remain bounded as before.

J1df0201c has a14.595-degree maximum half-step and low elbow, but fifteen
sampled arm/torso-contact phases: FAILED. Moving the arm farther down independently
of the torso is not an acceptable solution.

K changes timing rather than the valid contact-free I path. retime.py builds
an arc-length clock from actual native upper/forearm/wrist rotations, with
fixed141/153/177 anchors. It resamples the WHOLE equipped body together, not
the arm against a differently timed torso. The original body's step/path and
2.4-second duration are protected, while per-frame phase is intentionally changed.
Preservation is therefore checked against the original C at the recorded source
clock, not falsely asserted unchanged at the old frame number. Donor foot targets
use that same explicit source clock and the original2e-5 gate; no threshold waiver.
Complete actual native contacts, movement speed, hand mounts, pose guards and
RGB multi-view output must pass their independent scopes before sharing.

## Retimed K Findings

Kb06932e0, complete native145 half-frame samples: peak elbow27.99996 degrees
versus rejected R31's111.24, reach ratio0.970660, elbow0.386987 below the hand,
0.200630 outward at contact and0.304221 maximum during drive/recovery. Actual
blade forward dot0.939693 (20 degrees down), not a straight horizontal blade.
Original actual gear mounts drift at most3.815e-6. Scoped equipment/body/helmet/
shield/glove and upper/forearm-torso triangle contacts0; protected assets0 deficits.
Maximum half-frame rotation11.917823 degrees, exact recovery within1.159e-6.

The COMPLETE equipped gate still FAILS: donor ankle target error4.991148e-5,
above unchanged2e-5. Old C/I baseline2.087952e-5 already failed, but K's
resampled value is larger and is not labelled purely inherited or waived.
The mapped clock changes interior phases by up to5.505602 frames; total length,
contact/recovery anchors and original body path remain protected. This is not
exportable and is not an author motion, wrist-comfort or timing approval.

Front/right/quarter/game chronology then REJECTS K's intermediate blade turn:
actual drive minimum forward dot-0.027734, despite its correct contact. The
regression now checks the ENTIRE141..153 drive, not only endpoint blade aim.
The remaining original high-elbow/low-hand windup cannot extend through this
physical grasp while keeping the blade forward. Timing alone does not repair it.

L's new chamber trial fails the original wrist cone and is not saved/promoted.
The first endpoint search also exposed an inward elbow branch; endpoint search
now explicitly requires positive outward clearance and elbow below the hand.
M7eabf08e uses a checked low-elbow chamber with the same blade aim/physical
grasp,120-degree preparation flex and28-degree contact. Original body clock is
again unchanged. Native wrist shaping stays inside34.8, not a widened bound.
M has0 sampled contacts and6.090-degree half-steps, but actual drive elbow0.474
and blade forward minimum0.744913 still fail. N bounds the shoulder-relative
elbow on this shorter, non-sideways direction path; unlike I's old opposing
directions, it does not start from the high-back elbow. Saved gates remain
unchanged; no endpoint or elapsed-time pass substitutes for complete motion.

## Review Pass N, Not A Completed Thrust

Na6c5f01f is the current LOWER-ELBOW/EXTENSION review pass, not a successful
complete thrust. Native145 half-frame checks: peak28 degrees/reach0.970660,
elbow0.386987 below hand, outward0.200630 at contact and0.300000 throughout
drive/recovery. Original C raw body/step/clock and all protected finger controls
differ0; original native bounds and actual equipment/geometry/materials retained.
Three actual native guard rejection fixtures pass. Scoped actual body/weapon/
shield/helmet/glove and upper/forearm-torso contacts0, speed6.090337 degrees/half,
mount3.815e-6, ready return1.159e-6.

Full-drive blade direction still FAILS: minimum forward dot0.708596, with
sideways/downward drift midway, versus the target0.8. Peak alone is correct20
degrees down/forward dot0.939693. The original ankle target also remains failed
at2.087952e-5 above unchanged2e-5. Do not call the whole animation corrected or
exportable. The author must see the complete motion, not only flattering contact
frames. Cloth remains hidden, not claimed baked or safe.

O and P demand exact forward blade aim and stop at142 under unchanged native
constraints/continuity. Q allows up to15 degrees yaw and shares axial rotation
between forearm and wrist; it still stops at145. None is saved/promoted. These
are failures of these particular trajectories and bounded greedy fits, NOT proof
that a correct thrust is anatomically impossible or permission to change the
author's protected grasp. Revisit coherent chamber/body/hand source coordination
for the remaining blade drift; do not stack more endpoint-only fit claims.

## Acceptance Checks

| Requirement | Independent saved-scene evidence |
|---|---|
| Actual thrust extension | Peak elbow below40 degrees, reach ratio above0.94; R31 fails111.24 degrees |
| Lower/tucked elbow | Actual elbow below hand, outward shoulder gap below0.3 at contact; inspect full path |
| Fixed physical grasp | Original finger rotations, sword/hand socket matrix/inverse, actual glove/metal contacts |
| Moving wrist remains bounded | Same original guard; excess-bend/finger/disabled-hinge native rejection fixtures |
| Body and appearance preserved | Saved raw controls except RightArm/ForeArm/Hand, original assets/rest/limits signatures |
| Continuous equipped motion | Fractional native pose speed, actual sword/body/shield/helmet and upper/forearm torso surfaces |
| Reviewable complete action | Native RGB six views, all preparation/drive/recovery phases inspected; no static cloth presented as physics |
| Honest completion state | Numerical and visual scopes separate, author verdict/open failures retained, no export promotion |
