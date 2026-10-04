# Current Cataphract / Mameluke inherited rider audit - R32

Author reports the copied Mameluke has a warped shield hand and a collar patch,
and asks whether those remain on the Cataphract. The Mameluke frozen donor is
R26 crescent/star; current shield previews use R25's mounted assembly with
isolated R31 shield libraries. R26 and subsequent rounds changed shields,
not the rider anatomy or collar. No hand/collar repair has been made in these
shield rounds. Mameluke design_r4/contract.json explicitly records the inherited
broken hand and collar patch as correction requests. Keep both unresolved on
Cataphract; static shield approval does not approve the underlying rider.

Read-only script: candidates/rider_inheritance_audit_r32/inspect.py.
It compares actual mesh/weight/UV/state/world matrices, rig rest/pose and left
digit bases in the frozen Mameluke donor and current Cataphract source. It
renders close-up hand/collar views with production Cycles lighting. The shield
is hidden only in hand diagnostics; the source files are never saved.

Issues:
- CAT-R32-HAND: shield-side hand looks warped up close. Identify actual inherited
  finger/hand pose and glove skinning before any corrective fitting. Earlier
  preservation checks proved identity to their source, not a natural grip.
- CAT-R32-COLLAR: inherited collar patch is reported ugly. Identify exact visible
  mesh/material and coverage before removing or replacing it; do not make an
  unreviewed hole in the neckline.

Confirmed by reopened scenes: hand mesh/weights/UV/state/world transform,
gorget, slit liner, torso, rig rest/pose and left digit bases match exactly.
Both defects are visible on the current rider. The collar patch is the old
Byzantine_Mail_Gorget: 68 vertices / 48 faces; frozen inventory bounds place it
at the neck (Z 1.988-2.055 m), whereas the slit liner is down at 1.261-1.630 m.

No repair is claimed here. See closeups.png and the four production renders.
The two initial hand diagnostics retain old shield paint in the foreground;
the board was hidden and the hand is visible. This limit is recorded in audit. No game or other unit changes; Mameluke worktree is read only.
