# Icon Bearer: settle cloak on a slower source clock

The author accepted the borrowed Varangian sword motion and rejected its late
cloak return: “That's good, that's fine. The cloak doesn't return to rest before
the animation completes you might have to slow it down and then speed it up
in-game so the animation is fast.” This approval covers the shown body motion;
it does not approve an unshown new cloth bake or an installed attack.

**Current: R11 is a complete four-angle proposal. The cloak returns much
closer to its resting drape, but the local endpoint guard remains RED.**
The wind taper is not a verified settling fix. See R11_REVIEW.md and
CURRENT.json; no export/install promotion is allowed from this record.

Preserve the R6 complete scene and the byte-identical R4 body checkpoint. Source
authority, human-animation provenance, original grip fitting and failed R1–R6
trials are in `../varangian_cut_r1/`. No change to the native rig, fingers,
equipment geometry, materials, accepted thrust or installed cheer/runtime.

## Actual change and checks

`retime_body.py` maps the entire native action and all three independently keyed
clasp/fastening actions to the same slower clock. Every original linear channel
follows that map; missing slope-break keys are inserted at their original
evaluated values before retiming. Bones are not reposed. All65 native bones,
sword, standard and independent clasps compare with **zero matrix difference**
at181 corresponding source quarter-frame poses before saving. R7's separately
reopened body audit covered541 native quarter poses and136 equipped frames;
the current complete scene has its own saved equipped audit.

`bake_cloth.py` reuses the hash-pinned R6 recipe: gravity, native cotton mass,
sewn targets, constant cape air damping 12, steady wind without noise, current
helmet/armor/sleeve/scabbard/pole/sword collision geometry and weighted banners.
The longer source clock drives a new complete bake; no cache is retimed as a
substitute for simulation. Cape display keys are verbatim native cache positions.

The historical recipe requests12; direct inspection shows Blender4.4 clamps
that property to **effective10**. R11 preserves10 explicitly. Historical
configuration receipts are unchanged; native_settings_r10.json records the
actual RNA property and hard maximum. R11's new force envelope reaches
headwind5 during the cut and drops to0 by source115. Only the cape is rebaked;
the independent R10 banner caches, print and weighted pendants are preserved.

`measure_settle.py` reopens R6 and the new complete scene and checks the actual
evaluated cape vertices at recovered body posture. The local guard is <=25 mm
RMS position difference, <=100 mm maximum and <=100 mm/s runtime RMS velocity.
It is deliberately tied to **active recovery**, not a later still-body tail.
Thresholds are review guards, not a universal cloth standard. Numerical success
does not establish all garment clearance, a repeated simulated cycle or author
approval. The actual result and residual contacts belong in CURRENT.json.

R7's 3x/air12 attempt fails at recovery (79.58 mm RMS / 271.42 mm maximum,
700.90 mm/s runtime RMS velocity). R8 uses the identical R7 body with constant
air1: it fails more strongly (186.40 / 862.82 mm, 1489.84 mm/s), and actual
quarter/side/rear production probe images confirm the cape trails behind.
Both source scenes, caches and reports remain preserved. R9 restores air12
and slows the whole source9x; it still fails at active recovery (46.21/202.23
mm,568.02 mm/s). The current R10 physical-time hypothesis is in R9_REVIEW.md:
give late recovery more native time, then invert the map into original phase
time. The numerical guards stay unchanged. See CURRENT.json for the actual
latest result and review state; earlier attempts are rejected evidence.

## Clock and no extra pause

R7/R8 retained85–130 at145–280 and checked the nominal recovered boundary255;
R9 retained it at205–610 and checked535. Their later diagnostic holds do not
count as recovery and cannot become a wait between attacks.

R10/R11 use the actual first fully recovered stored pose121.75. The complete native
body basis matches entry within7.16e-7; independent fastening world matrices
within1.20e-7. The previous analytic121.6667 boundary preceded that saved key by
2.8 ms. This trim correction alone does not explain or solve the late cloak.

| Original phase | Native frame | Purpose |
|---|---|---|
|85|325|Settled starting pose; original initialization retained.|
|115|595|Early motion at9x slower native time.|
|121.75|919|Late recovery at48x slower time; **actual review/export endpoint**.|
|130|952|Original held segment, diagnostic only.|
|190|1192|Original held key retained beyond the bake.|

The simulation runs1–997. Review/export stops at919; neither919–952 nor the
simulation tail may hide unfinished cloth return. `render.py --step 9 --settle
0` samples38 original phases85–121.75 using `clock.py`, including the exact
completed pose. The four fixed production-material cameras are quarter, side,
rear and game. `package.py` uses those same pictures for a native30 fps video
and a fast90 fps video mapped to **original source phase time**. Active body
duration is1.225 seconds. The final phase is retained once; encoding adds only
the disclosed final-sample quantization (not a standing recovery tail). GIF
timing is rounded to10 ms. No cloth vertices are filtered or blended.

For later implementation, apply the inverse clock **exactly once**. Prefer
rendering the slowed bake into the existing active sprite bank by original
source phase, preserving complete delivery/recovery, the established bank
duration and accepted controller playback/cadence. The new piecewise clock
cannot use a single9x game multiplier. Do not resample to the old phase timing
and also multiply the controller. Native damage events and image playback are
separate. Preserve continuous attack chaining. No sprite/runtime/game change
is made in this art round.

## Reproduce, headless

Run from the repository root using Blender 4.4 and the existing hidden runner.
The original R7/R8/R9 commands and executed recipes remain preserved. For R10:

1. `retime_body.py --revision 10 --factor 9 --first 325` (fresh output only).
   The script checks the entire mapped equipped path before saving and preserves
   a byte-identical `_BODY_ONLY.blend`; the cloth bake rewrites `_INPUT.blend`.
2. `bake_cloth_r10.py` on `_INPUT.blend` with `--cape-air=12 --settle-drag
   --settle-cape-only --cape-sleeve-colliders --cape-scabbard-collider
   --ground-collider`.
3. `measure_settle.py --folder=D:/CodexArtReviews/icon_bearer_varangian_cut_settle_r10
   --require`, then `audit.py` on `_LOCAL.blend`.
4. `render.py` on `_LOCAL.blend` with `--out FRESH_FRAMES --step 9 --settle 0`.
5. `py -3.13 package.py --frames FRESH_FRAMES --out MEDIA` (Pillow/imageio_ffmpeg).

Keep the source body copy, failed reports, executed recipes and caches. Inspect
all phase sheets, delivery details and the start/end pair before the author's
review. Only a later approved art export/deployment may change game assets.

For the current R11 trial, use the frozen R10 complete scene and its whole
cache folder, then run `bake_cape_r11.py --source-sha R10_COMPLETE_SHA` in a
fresh R11 output directory. It begins by copying that scene/cache before any
Blender modifier disposal, protects the byte-identical body checkpoint and
checks copied banner cache hashes. Then run `measure_settle.py` with the R11
folder, `audit_native_inputs.py` and `audit.py` on its `_LOCAL.blend`, and the
same complete `render.py`/`package.py` flow. The gate still fails; do not use
`--require` success or a later held frame as evidence that it settled.

The saved solver is hidden because a frozen native display renders the cape.
To inspect effective animated force values, expose that solver object with
its cloth simulation disabled. Reading its hidden RNA alone gave stale wind0;
the corrected diagnostic now checks the real evaluated envelope and stores
its curve values. Actual pin and equipped-pose/cache checks remain mandatory.
