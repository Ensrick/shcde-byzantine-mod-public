# Sword/shield walk: complete carry preview

Author request: “Good, next what does the walk animation look like”. The preceding
weapon-only still's longitudinal orientation is approved; this does not approve
the full walk or its physical fitting. Complete action approval remains pending.

Protected source: `art/varangian/review/onehand_walk_r2/Varangian_OneHand_Walk_R2_sword.blend`,
SHA256 `300906a0923ebd5f13c51bfb8727ef399c69c87ede2657a16c107fbbc08c96b3`.
Human-authored CC0 Quaternius `UAL2_Standard.glb`, `Walk_Carry_Loop`, supplies the
original two-second body cycle. The author liked its walking motion on October7.

Isolated output: `art/varangian/review/sword_walk_carry_loop_r1/candidate.blend`,
SHA256 `ab8377bc804c546ccedb4e750d7d2c6e73fa13355fcfb091bfe862cf56a9e4b0`.
Only the sword's axial transform and proposed shield carry are revised. The sword
rotates30degrees around its local longitudinal Z axis with its origin/axis fixed.
The left upper-arm calibration follows the shield proposal; the shield keeps a
constant mount to the left forearm. Original right arm/hand/wrist/finger animation,
legs/body/timing, mesh data and materials remain intact. No added wrist rotation.

`validate_saved.py` verifies the saved candidate against121 original half-frame
samples, including1005 evaluated hand vertices at every sample. Actual contact
reports are in the output `manifest.json`. Unchanged source pose and hand skin
errors are zero. Named contact checks are **not a physical-fitting pass**: sword
pommel/backing and shield/armor contacts remain unresolved. Handle contacts are
classified separately. No complete containment/anatomy certification is claimed.

Source cloak is its existing baked shape-key motion, including its existing loop
crossfade; this batch does not perform a new cloth solve for the changed shield.
Original in-place motion is retained. Runtime speed/travel, export and in-game
integration are untested. No approved scene or shared game state is modified.

`render.py` produces60 unique native frames at30fps in game/quarter/side views,
420x480, Cycles CPU6samples. `package.py VIEW` verifies hashes, builds complete
native contact banks and looping GIFs. `encode.py` repeats the same60 native
frames three times for6second30fps MP4s; it introduces no interpolated frames.
See `VISUAL_REVIEW.json` and `REVIEW_RECEIPT.json` for actual inspected coverage
and media hashes. Self-review does not imply author approval.

The first builder's post-save bookkeeping failure is preserved separately;
see [INCIDENT.md](INCIDENT.md). `build_r2.py` fixes invalid reopened RNA references,
but the saved candidate was independently checked with `validate_saved.py` rather
than rebuilt. Use bundled Python with UTF-8 and headless Blender4.4, two threads,
hidden and below normal priority. Do not duplicate an active owned worker.
