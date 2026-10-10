# Border Rider spear movement correction

Author direction, 2026-10-09:
> Both the alert and resting animation should have the spear up. Going from that
> to moving should have some movement transition where they point the spears.
> Spears are only pointed forward while galloping.

Confirmed behavior:
- Relaxed idle: upright spear; retain the approved R137 rest and original grip.
- Attentive/selected idle: upright spear. The older approved level-lance R136
  attentive pose is superseded for this part only; preserve that checkpoint.
- Slow walking/carry: upright spear, consistent with forward only at gallop.
- Galloping: the approved forward lance riding pose.
- Starting gallop: complete whole-arm lowering action from upright to forward,
  preserving the palm mount, original fingers, joint limits and mounted posture.
- Stopping: raise the lance back to upright with matching endpoints.
- Attacks remain target-height thrusts; bow use still changes equipment instantly.
  This does not reopen the rejected manual ranged/melee mode or draw/stow animation.

Status, 2026-10-10: OPEN. Separate complete native attentive and start/gallop/stop
actions are built and under 3D review in this folder; see README.md and exact
native/cloth/render receipts. They have not been exported or installed. This is
separate from the seven-pattern shield appearance approval. The current installed
R138 snap and failed shooting layer/variants/back-spear integration remain
recorded and unaccepted. Numerical candidate checks are not author acceptance.

Current source-path finding (read-only inspection):
`runtime/border-rider-actions/src/ActionRouter.cs` routes native horse slots
below 128 directly to the forward-lance `riding` bank. The driver in
`src/Plugin.cs` has an upright lift only when returning to an unselected idle;
there is no lowering stage on movement entry, and selected idle uses the older
level-lance `spear_attentive` source. These are reproducible code facts consistent
with the author's snap report, not a live capture of every native gait branch.
Both layers must share one identity-guarded transition clock; shot/death/attack
interrupts, orders cancelled mid-transition, turning and selected/unselected
stops need bounded checks. A repeated paint callback must not restart the motion.

Implementation gate: inspect actual movement-entry/exit presentation and native
timing before assigning clips. Do not assume stock units provide a usable native
transition bank. Show the complete entry, gallop and exit in multi-angle native
previews before any sprite export or live installation. Preserve the current
horse/cape, bow-case saddle mounting, anatomy, weapon length and shield fit.
