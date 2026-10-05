# Claude hand-off — Border Rider / shared mounted art

Date: 2026-10-05. The author requested a hand-off and stopped work for now.
Resume only when directed. This covers Border Rider art and shared Cataphract
mount/shield sources; it does not take over the other chats.

## Start here

Repository: `C:\Users\danjo\source\repos\shcde-byzantine-mod`.
Read root/art `AGENTS.md`, [CURRENT_ART.json](CURRENT_ART.json), and the
[animation checklist](ANIMATION_CHECKLIST.md). Other chats have extensive changes
in this checkout. Preserve them; never stage/reset the whole repository.

**No R89/R90 author approval, sprite export, staging or installation occurred.**
These cape/shield changes are review drafts. The older installed package is
separate. Do not tell the author these drafts should already be visible in-game.

## Approved motion to preserve

- R80–R87 eight relative riding-shot aims, accepted Oct 4:
  “Good, next! All 8 look good!” [Combined video](review/riding_front_left_r87/eight_riding_aims.mp4).
- R88 eight stationary relative shooting aims, accepted Oct 5:
  “All good, what else?” [Combined video](review/stationary_bank_r88/stationary_eight_aims.mp4).
- Last committed bank checkpoint before this work: `b9c30ba1`; previous records
  `d50bbca6` and `26304fd6`. Earlier accepted rest, victory and deaths are indexed
  in CURRENT_ART/checklist. Preserve original fists/fingers, connected wrists,
  horse/seat, approved bow flex and outward shield arm. Do not restart every
  direction or use rejected rear/low-jab probes as approved substitutes.

Eight horse facings and two-layer export coverage are separate from these eight
relative aims. They are not 64 new performances. Carrier audit finds no independent
ladder/dig/flinch/high-low/jog block. Selected stance and cheer need explicit routing.

## Current previews — new author review pending

| Draft | Preview | Actual coverage |
| --- | --- | --- |
| R89 cape + teardrop | [MP4](review/mantle_motion_r89/riding_loop_cloth.mp4), [GIF](review/mantle_motion_r89/riding_loop_cloth.gif), [phase stills](review/mantle_motion_r89/riding_loop_cloth_phases.jpg) | One complete forward riding shot, back/quarter cameras, four-second loop repeated three times in MP4. |
| R90 teardrop fitting | [Three views](review/teardrop_option_r90/fitting_views.jpg), [full mount](review/teardrop_option_r90/chi_rho_full_mount.png) | Alternate Cataphract shield on original forearm carrier; round option preserved. |
| R90 patterns | [Nine-pattern gallery](review/teardrop_option_r90/pattern_gallery.jpg) | Existing accepted Cataphract designs; Border Rider appearance not approved yet. |

## R90: representative fitting checks pass

Source: `art/cataphract/shields/teardrop_review_catalog.json`. Accepted donor
board/paint and native texture/UV/team field are reused. Nine designs: white/gold
chevrons, white/gold diagonal, gold Chi-Rho, gold cross-Bs, gold four-discs,
crescent-star, white flower-border.

Face height 0.70 m; uniform donor factor 1.2085213 on inherited carrier scale
0.64. Donor anchor `(0.4332,-0.0063,0.2927)` maps to round pivot
`(0,-0.017,-0.007363)`; X −90 degrees maps donor face/up. Additional normal
clearance is **4 cm**, pitch zero. Original forearm straps/handle stay; only
round wood/rim hide in the alternate. Initial 0–1 cm trials failed rear turns.

`fit_probe.json`: 64 representative native samples over all eight stationary
aims, including separately approved rear curve. Existing motion guards and
protected geometry/material signatures pass. Sampled bow/string/arrow/torso/horse
shield contacts are zero. This is not exhaustive gait/action/cloth clearance.
See [R90 README](review/teardrop_option_r90/README.md).

## R89: native cloth exists; fit and audit unfinished

Source: R60 waist-length mantle/tight neckline/chest clasp,
`review/mantle_neck_r60/receipt.json`; source SHA-256
`8576d3586eaebc2dd00b67d432c038101f2d42ab5cf4d44136dcf5e64d5489c9`.
Only four garment objects appended. Subdued woven team material
`BR_R58_Team_Tint`, roughness 0.86, original noise/bump retained.

Exact approved R80 action captured at 30 fps, 120 displayed frames plus endpoint,
release 2.05 seconds. Original fists, connected anatomy, native joint lengths,
seat and upper/lower transport checks passed 121 samples. Frozen world actors
retain UV/material assignments. Topology-changing bowstring uses exact separate
meshes/visibility per sample rather than a false fixed-topology shape key.

Input starts from original R60 cut, not folded settled rest lengths. First 49
neckline vertices pinned; front opening widens 22→85 degrees by row six so lower
panels cover the back. Existing 15×49 topology retained. Radial ray fit uses the
outer union of segmented torso/shoulder/hood/upper-arm hulls; maximum input
correction 55.283 mm. This is pre-physics fitting, not body editing or post-bake
inflation. Torso-reference binding independently measured <0.839 micrometre
error: incorrect chest binding was not the cause of bad drape.

Bake: 90 settling frames + six 120-frame cycles = 811 native samples, quality 10,
collision quality 6, margin 7 mm/self 4 mm, mass 0.3, air damping 10, bending stiffness
0.12, tension/compression/shear damping 15 and bending damping 8. Two-sided
colliders; **wind/turbulence/pressure off**. Actor clocks/visibility repeat exactly.
Restore R60's 6.5 cm rearward slung-spear allowance through chest transport;
active palm/melee mounts unchanged. R90 board follows original shield carrier.

Raw final-cycle seam **61.962 mm**, peak armor intersections133 triangle pairs;
arms/horse/quiver/spear/shield zero. Display loop is an explicit **3D smoothstep
blend of adjacent same-body-phase native cloth cycles**; preserve raw source.
Loop seam zero, pins unchanged; deviation up to **103.238 mm** from latest raw
cycle. It is not pure raw physics or sprite interpolation. Loop armor crossings
peak **148**; other listed contacts zero. Collar/shoulder clearance is pending.

Fresh-saved audit matched all 811 raw cloth keys to NPZ and checked physics flags/
colliders, then failed evaluated-vs-original material datablock pointer equality
on `Arms`. Slot names match (`MI_Peasant`, `MI_Regular_Male`), which does not
prove semantic equality. Depsgraph copied IDs are a possible cause, unconfirmed.
Compare original effective slots/material/image signatures correctly; do not
bypass the guard. No completed `riding_shot_saved_audit.json` exists. Loop fresh
file audit is also pending. Generation-time checks are narrower evidence.

> **Resolved by R89b (Claude, 2026-10-05):** the depsgraph-copy cause is confirmed.
> `verify_mantle_r89b.py` compares against the original datablocks; the raw and
> loop fresh-file audits both pass. See the [R89 README](review/mantle_motion_r89/README.md).

## Sources, tools and reproducibility

See [R89 README](review/mantle_motion_r89/README.md) for the rebuild sequence.
Scripts in `candidates/shared_mount/`: `mantle_motion_r89.py` protected capture,
`refit_saved_mantle_r89.py` solver, `loop_mantle_r89.py`,
`compose_mantle_r89.py`, `verify_mantle_r89.py`, `teardrop_option_r90.py`,
`probe_teardrop_fit_r90.py`, and diagnostic probes.

`riding_shot_receipt.json`, `riding_loop_receipt.json`,
`riding_loop_media_receipt.json` contain source/candidate/sample/output hashes.
Keep hash-linked receipt bytes unchanged. The new separated capture/loader path
was parsed but **not rerun after refactoring**; clean rebuild remains unverified.
Existing final raw/loop scenes are the actual generated evidence.

`review/mantle_motion_r89/_work` is a junction to
`D:\CodexArtReviews\border_rider_review_scratch\r89_work`.
Raw scene/samples: `_work/segmented/riding_full_cycles6.blend` and
`riding_full_cycles6_native.npz`; loop: `riding_loop_fit.blend` and
`riding_loop_fit.npz`. Native frames and bphys also live there. Large files are
ignored local dependencies, not in Git. Another host needs transferred/rebuilt
prior source scenes and caches; repository alone is not a complete bundle.
Do not fill nearly-full C: with these files.

Use hidden headless Blender 4.4 wrapper `art/varangian/gear/run_blender.ps1`, one
owned job at a time. **No desktop control, game/Steam launch or automatic deploy.**
Read runbook/modeling/animation guidance before further edits.

## Rejected approaches — do not repeat

- One broad upper-clothing hull bridged shoulder/hood concavities: 175 initially
  buried vertices, 86.7 mm penetration, later 1,842 armor crossings / 233 mm seam.
  Keep failed scene only as diagnostics and protected frozen-action capture.
- Nearest-face normal distance was unreliable near convex edges and produced a
  bogus 538 mm projection. Use hull halfspaces/radial outer-union fitting. Long
  front panels also failed a bounded input-fit guard.
- Three cycles left 83.469 mm seam; six improved it but did not make raw physics
  periodic. Enabled colliders or more cycles do not prove valid drape.
- Proxy render visibility alone did not fix the bad garment cut.

## Next steps, one reviewable change at a time

1. Show current cape/alternate-shield previews when author resumes; get appearance
   feedback before expanding them to every action.
2. Resolve material comparison properly; complete fresh-file preservation audit.
   Verify the refactored capture/loader before claiming a clean reproducible build.
3. Refine collar/shoulder cloth clearance while preserving body/fists/approved
   motion/shader/raw sources. Review a complete action, not a selected still.
4. Carry final round/teardrop shields and mantle through stationary shots, all
   riding aims, rest/attentive/riding, both lance attacks, cheer/deaths/transitions.
   **Standing cape has not been completed here.**
5. Complete native combined melee events at phases 8/17, timing/layers, eight
   facings×eight aims, asynchronous gait clocks, six coats, independent patterns,
   team mask/shadow and corpse holds.
6. After author approval/checks, export the new private assembly, stage/install
   with a receipt and provide specific in-game tests. Preserve ordinary Horse
   Archers/stock units. Sound/stats/editor/recruitment/selection pools have separate
   runtime records; this art work did not implement or verify them.
