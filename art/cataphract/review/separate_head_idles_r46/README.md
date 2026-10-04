# Cataphract: separate resting head idles — R46

Author direction: separate the head shake from the head turn, and make the shake infrequent. This supersedes R45's combined head motion. **Motion candidate for 3D review; not exported or installed.** Approved R43 Black horse, mace, small round white-flower shield, original fists, carry pose, materials and geometry are retained.

## Two complete clips

Both clips last **3.6 seconds**. The rider and existing cloak bake run at the slower R45 clock; the horse's torso, legs and tail retain their **1.8-second** native body clock. Seat and equipment follow measured parent frames, rather than independently floating in world space.

- `head_turn`: one gentle native head/neck excursion, source frames 0→30→0 over the full 3.6 seconds. No added shake.
- `head_shake`: neutral local head/neck outside **0.70–1.30 seconds**. One quick 0.20-second onset and a smoother 0.40-second return along the **same** native path, source frames 0→20→0, rotational gain 2.65. The remaining donor trajectory is excluded because it contains another directional excursion. All three neck joints and the head follow the coordinated native chain; no detached head translation.

The repeated motion in R45 came from layering an accent over the continuing normal head sway, and using a recovery path that contained another turn. These clips replace the normal head channels rather than stacking motions. The head-shake GIF repeats its complete clip for inspection; that is not its intended frequency in-game.

## Prepared rare-idle policy

`idle_selector.py` is a **Python reference for later runtime integration**, not an installed game hook. Each unit owns its seeded selector and remaining pool: seven gentle turns and one shake. Randomly draw from the remaining eligible entries, refill only after all eight are consumed, and require at least **four gentle idles between shakes**, including across pool boundaries. This gives one shake per eight complete choices, averaging roughly 29 seconds of uninterrupted resting time, with a minimum 18 seconds between shake starts at normal speed. Other resting variants can be added later while preserving the rare-action policy.

Call the selector once at a whole-clip entry or seam, never on every update or frame. Seed from match seed plus stable unit identity so units do not shake together. Movement/combat interrupts playback without consuming additional choices; retain the cooldown across interruptions. Save the remaining pool, cooldown and RNG state; remove state on despawn and avoid stale state on unit-ID reuse. `check_policy.py` checks bag counts, spacing, JSON save/load continuation, single-pulse timing, clock seams and review durations.

### Carrier integration still required after approval

The existing Knight-based Cataphract tables replay and reverse the ordinary twelve phases repeatedly. Baking the shake into that ordinary cycle would make it repeat again. Provide independent whole clips and trigger the rare action once, without that table's repeated/reversed playback. Preserve the correct horse-facing, eight sprite views, both mace/lance carrier families and protected vanilla slots. Gate dispatch to `byzantine:cataphract`; the existing Vanguard relaxed-idle hook is not a generic Cataphract implementation. Allocate and verify the real slot ranges before export, then wire the reference policy into the actual runtime. None of those steps has been performed by this review.

## Reproduce and verify

From the repository root, with headless Blender only:

```powershell
# Generate the compatible source-relative rider samples with the R44 extractor.
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/rest_current_r44/extract_motion.py -Tag cat_r46_source -TimeoutSec 600
New-Item -ItemType Directory -Force art/cataphract/review/separate_head_idles_r46/_work
Copy-Item art/cataphract/review/rest_current_r44/_work/source_motion.json art/cataphract/review/separate_head_idles_r46/_work/source_motion.json
python art/cataphract/review/separate_head_idles_r46/check_policy.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/separate_head_idles_r46/render.py -Tag cat_head_idles_r46 -TimeoutSec 1800
python art/cataphract/review/separate_head_idles_r46/compose.py
# Inspect every QA sheet and both complete loops before recording the review.
python art/cataphract/review/separate_head_idles_r46/finalize_review.py
```

The R43 scene and SHA come from `art/horse/kenchoo_coats/darker_black_r43/receipt.json`. Rider motion uses only the five rest-compatible spine/head channels recorded by R44, quaternion-interpolated from the complete mounted source; protected limb/finger bases remain unchanged. The inherited native cloak cache is `art/cataphract/review/varangian_torso_r1/_work/native_cloak_idle_raw.npz`. Inputs and hashes are recorded in `manifest.json`; raw samples and derived renders remain local/ignored under the existing horse-source policy.

Render evaluation can silently replay assigned action channels and erase edited head poses. The adapter evaluates the untouched donor, captures the complete horse pose, temporarily unassigns its action for rendering, and restores it before the next sample. Actual matrices for both rigs must stay within 0.000002 after **every** image. Preserve this render-time guard, not just pre-render checks.

Review coverage: both complete 3.6-second loops, full-mount quarter view and opposite-side horse-head close-up. All 72 time samples per clip receive motion checks at 50 ms intervals. The gentle clip renders 24 phases; the shake renders 33, with finer 50 ms samples through the event. GIF durations preserve actual time. QA sheets expose every rendered frame. Native Cycles/hoplite-b lighting and approved team colors are unchanged.

The cloak replays an existing Blender cloth bake; this is not fresh collision-aware physics. Horse barding remains skinned/shrinkwrapped, and plume remains rigidly head-following. Inherited cloak contacts, fresh physics, alternate weapon/shield action clearance and complete variant testing remain pending. Numerical checks and internal sheet inspection do not substitute for the author's visual approval.

## Completed checks

All six QA sheets were inspected, covering the complete turn, shake onset, recovery and remaining quiet portion from both cameras. **144 motion samples and 114 fresh post-render pose checks passed**, with zero protected rider-basis drift, zero non-head horse-basis drift and zero post-render drift. Maximum local head angle is 21.24 degrees. Source geometry, UVs, weights, rest frames and materials restore unchanged. All four GIFs decode to exactly 3.6 seconds. The inherited cape/torso contacts reach 16 triangle pairs; sampled cape/horse, cape/hind-barding and cape/shield contacts are zero, without claiming full collision freedom. See `review_receipt.json` for scope and pending work. Motion remains PROPOSED.
