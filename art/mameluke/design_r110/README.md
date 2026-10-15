# R110 — full-speed riding on both current armor styles

Author2026-10-14 approves all four R109 slow-riding combinations, then requests
full-speed riding on scale-mail/lamellar and saber/lance. Exact R109 source/media
hashes and quote are in its new approval record; old receipts/backups stay frozen.

R76 is the already approved coordinated forward-lance gallop; R84 its saber
version. Preserve the entire original0.8-second horse gait and the neutral-relative
spine/neck balance rotations, including their phase-one offset. Use original R74
neutral capture as the delta reference; preserve the current R109 fitted rider's
own anatomy, shoulders, left shield arm, original hands and canonical mounts.
The native right-arm channels carry their source weapon stance, with a bounded
up-to3-degree End control fit toward the current straight-wrist baseline only if
the current metal cuff clips. Scale/lance selects2.5-degree X reduction; saber
uses the source carry unchanged. The lamellar roll extension was rejected and
abandoned. Lamellar/lance instead retains the exact source wrist and uses a
separate bracer copy with2.5mm distal cuff relief fading to zero60mm proximally.
All original bracer data remain intact and active for saber; only the existing
R103 right-cuff region changes on the copy. Native LBS inverse reconstructs the
actual skin below0.3 micrometre. No topology/UV/skin/mask/material/finger edit.
Every trial and selected delta is recorded; the
exposed-hand/weapon gates stay unchanged. No finger/hand geometry, arm length or
control limit edits are authorized.

Gallop has26 source body/armor/tack/underlap surfaces, not the walking garment
copies. Append those exact native baked shape tracks. Material roles are resolved
to actual current outfit bindings before append; explicit aliases cover the
front/rear plate/trim, stirrups and tail-cover copies. Original horse/walking
surfaces stay present but hidden in these dedicated gallop banks. Current actor,
textures, palette, source actions and raw geometry remain protected.

Use `Mameluke_R110_presets` only in these gallop banks. Other actions and prior
R109 metadata are retained source data, not playable under this gear/visibility
lifecycle. Frozen R109 banks remain the slow-riding authority; R108 covers idles.

Run `intake.py`, then hidden `run.ps1 -Script capture.py -Tag capture_1` and the
per-style `build.py` / `preview.py` with `-Case scale` or `-Case lamellar`. Use a
fresh log tag; source snapshots and failed logs are retained. `mount_policy.py`
compares donor mounts only for the actual held/stowed loadout, while every actual
candidate parent still gets checked; see INCIDENTS.md and the actual regression.

Native40fps, frames1–33,0.8-second full gait. Review renders every original integer
phase1–32 and repeats the full cycle twice; GIF20/30ms timing totals1.6s. Camera
directions match R109; fit each entire equipped clip's measured bounds with16%
space so the forward lance and full horse remain in view. Game and lower-quarter
loops, six static directions and grip close-ups. Production Cycles lights/shaders,
headless Blender4.4, CPU2 and process-local OptiX; no saved preference changes.

Check65 half-frame source/saved poses and9 actual cuff/whole-weapon/26-horse-surface
observations per action, plus native limits and original asset signatures. These
are sampled checks, not full/continuous collision certification. The renderer
rechecks9 actual saved26-surface/cuff/weapon phases per action and derives fixed
camera bounds from rendered face vertices, excluding loose/bind-box vertices.
Original covered
forearm/lining overlap, scale underarm opening and gallop rear seam remain tracked.
Final solid horse coats/full finish/team/eight-facing gallery, combat, mounted bow
banks, deaths, export and game remain separate. Author native review pending.
No game/runtime/install/desktop or Downloads changes in this round.

The fitted bracer copy mirrors the original material role on activation; include
that role in later finish/team galleries. Its static relief is checked for this
constant carry, not all attack wrists. The horse surfaces use world-space baked
shape tracks: later facing export must prove a whole-assembly transform, not
rotate only the armature and leave those meshes behind. No eight-facing export
or lighting/facing proof is claimed here.

Current observed local fit issue: small dark/metallic waist-trim shapes appear
through the scale-mail sash in the counter-lean, frame9 grip proof. Exact native
part/cause is not yet isolated. OPEN_WAIST_FIT.json preserves the evidence;
do not hide it in pixels or mark the whole outfit/export accepted. Review is for
these complete riding actions; waist fitting is a separate pending correction.
