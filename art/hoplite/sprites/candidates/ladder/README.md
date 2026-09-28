# Hoplite private ladder art candidate

This folder derives the existing B4 ladder review's **12 phases × eight facings** from
`art/shared_motions/data/ladder.json` and renders them with the Hoplite's 64-sample
Cycles `hoplite-b` lighting, 384×384 canvas, whole-pixel ground pivot, native-size
57.37 px/m camera, shadow, and six garment/shield team-mask regions. The full
oval shield is mounted on `spine_03` in the B4 review position; the spear is
hidden. No rig or source outfit file is saved or changed.

The private atlas uses `body_pikeman_ladder-0` through `-95`, where
`slot = 8 × (phase − 1) + facing`. It has world scale **0.90** and team-mask
strength **1.0**, matching the installed main Hoplite manifest when this
candidate was prepared. It does not replace Pikeman's 888–983 slots, which
contain arrow-death art. All generated action, frames, pages, logs, sheet, and
validation report stay in this folder's ignored `out/` directory.

From the repository root, run:

```powershell
pwsh -NoProfile -File art\hoplite\sprites\candidates\ladder\run.ps1
```

The runner opens Blender 4.4 **headlessly**, uses two threads at BelowNormal
priority, and never launches the game. It verifies the reviewed shared-motion
hash and shield geometry before rendering, then checks 96 source/finished/packed
frames, native pivot and scale, team-mask alignment, hidden spear, pixel-perfect
atlas crops, and clipping. Review `out/review/ladder_8x12_native.png` at 100%.

This is **art only**, not an installed or playable climb. `runtime/preview/HOPLITE_LADDER_PROOF_PLAN.md`
describes the still-needed exact-Hoplite ladder permission, state 104 route,
private sprite guard, descent and destruction handling, and ordinary-Pikeman
safety tests. Do not wire these frames into ordinary Pikeman slots.
