# Sentinel R76 — chain shots from the existing archery stance

The author's 2026-10-08 direction replaces per-shot stepping into and out of
relaxed idle: “we already have the pose really, what we need is simply to make
it so he can chain attacks/shots from that pose”. R75 is preserved, uninstalled
and not approved. U-SEN-10 remains open. Existing R27/R31 source approvals
retain their historical scope; this is a new source integration candidate.

Reuse the original R27 full-draw pelvis/legs and original pre-draw bow-arm
hold. Keep that stance planted through retrieval, draw, native release and
recovery. The right arm uses the existing arrow retrieval/placement/draw;
recovery returns to combat ready, whose endpoint matches the next retrieval
start. No relaxed-idle frame or per-shot walking step is inserted. Bow/string
mechanics, original finger controls, equipment, masks, shields and native
projectile beat remain protected. No source blend scene is overwritten.

The current equipped level shot is rendered from four angles. Two complete
shots are composed back to back at the native 40Hz cosmetic cadence: 57 draw,
3 aim and69 release updates per shot. Arrow departure remains release45.
The preview includes16 leading/24 trailing ready updates (7.45s total), with
no gap between the two native3.225s actions. The join has a separate1.2s view.

Self-audit uses actual production poses and equipped skin. `verify.py` keeps
R75's measured rear-step travel as RED against the new no-per-shot-step
contract, then checks both planted feet, nonempty boot geometry, all126
arm/body poses, placed-arrow alignment, fixed string length and complete
bone/bow/nock continuity across the shot-to-next-retrieval seam. Passing these
checks does not certify dynamic balance or author naturalness acceptance.

The first string diagnostic used1e-7m and rejected up to4.47e-7m of braced
float32 world-transport residual. The protected R29 solver deliberately uses
a1e-6m braced shortcut, and its existing finish gate is1e-6m. The R76 check
now matches that original gate; no production solver or protected tolerance
was changed. Preserve the initial diagnostic result separately.

Human-authored support reference: Quaternius UAL1 Idle_Loop (CC0), original
source69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997,
complete31-frame/five-view diagnostic loop inspected. This is a stationary
support/upper-body-idle reference, not an archery donor or proof that this
modified shot is correct. The author specifically requested reuse of the
existing shooting pose/action. Initial reference invocation rejected an
external output path before rendering; the supported workbench output is
art/reference_workflow/output/sentinel_r76_idle_reference. Both logs remain
preserved externally.

External review: D:/CodexArtReviews/sentinel_chained_shots_r76.
No runtime changes, installation, game launch or desktop interaction. Original
relaxed/alert idles remain separate from combat ready. Other shooting heights,
initial entry/final exit from combat, combat-ready native routing, eight-second
idle playback and full export still need integration/review; exact-version
author in-game acceptance remains open. The future route must keep combat
ready across native inter-shot waits, exit it on walking/melee/death, retain
facing and preserve legacy fallbacks. This source preview does not implement
or test that runtime lifecycle.
