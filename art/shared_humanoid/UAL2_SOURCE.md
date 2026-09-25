# Quaternius Universal Animation Library 2 (Standard)

Downloaded from the official free Standard tier on 2026-09-25. This directory
contains only the original non-root-motion `UAL2_Standard.glb` and the license
text embedded in its archive. The full ZIP and paid Source tier are not vendored.

- Creator page: https://quaternius.itch.io/universal-animation-library-2
- Archive request URL: `https://quaternius.itch.io/universal-animation-library-2/file/17958478?source=game_download&as_props=1` (returns a short-lived signed ZIP URL)
- Archive member: `Universal Animation Library 2[Standard]/Unreal-Godot/UAL2_Standard.glb`
- Embedded license member: `Universal Animation Library 2[Standard]/License.txt`
- Original ZIP: 18,735,003 bytes; SHA-256 `4008ea208a604773a2b2177d965f0f5d3195498b5bf838c3f5785d68e95f2a68`
- Extracted GLB: 8,091,444 bytes; SHA-256 `8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8`
- Extracted license: 332 bytes; SHA-256 `6d01f55c6e4c49a2c9963e147e561945ae2c83958c8ca667d90a6bffdbfac061`
- License: **CC0 1.0 Universal**, as stated in the embedded
  [`LICENSE_AnimationLibrary2.txt`](assets/LICENSE_AnimationLibrary2.txt).
- Standard file includes 43 actions. The creator advertises 130+ actions for
  the complete library; do not assume all are in this free Standard archive.

## Rig compatibility

The GLB has 65 skin joints. Compared programmatically against our local
`UAL1_Standard.glb`, all 65 joint names, parent relationships, and local rest
transforms match (maximum tolerance 0.00001). This means UAL2 can use the
existing **UAL1-to-Peasant retarget mapping**. The Peasant model itself has a
different rest pose, so direct action assignment remains unsafe. Retarget,
bake, then visually inspect the equipped body and every contact point.

## Exact Standard action inventory

- `A_TPose`
- `Chest_Open`
- `ClimbUp_1m`
- `Consume`
- `Farm_Harvest`
- `Farm_PlantSeed`
- `Farm_Watering`
- `Hit_Knockback`
- `Idle_FoldArms_Loop`
- `Idle_Lantern_Loop`
- `Idle_No_Loop`
- `Idle_Rail_Call`
- `Idle_Rail_Loop`
- `Idle_Shield_Break`
- `Idle_Shield_Loop`
- `Idle_TalkingPhone_Loop`
- `LayToIdle`
- `Melee_Hook`
- `Melee_Hook_Rec`
- `NinjaJump_Idle_Loop`
- `NinjaJump_Land`
- `NinjaJump_Start`
- `OverhandThrow`
- `Shield_Dash`
- `Shield_OneShot`
- `Slide_Exit`
- `Slide_Loop`
- `Slide_Start`
- `Sword_Block`
- `Sword_Dash`
- `Sword_Heavy_Combo`
- `Sword_Regular_A`
- `Sword_Regular_A_Rec`
- `Sword_Regular_B`
- `Sword_Regular_B_Rec`
- `Sword_Regular_C`
- `Sword_Regular_Combo`
- `TreeChopping_Loop`
- `Walk_Carry_Loop`
- `Yes`
- `Zombie_Idle_Loop`
- `Zombie_Scratch`
- `Zombie_Walk_Fwd_Loop`

## `Walk_Carry_Loop` suitability note

This source clip has 61 samples at 30 fps over 2.0 seconds (samples 0–60).
Its first and last poses match exactly. It keys all 65 joints, so it supplies
a full-body walk. The source has **no spear**: both bent hands stay forward of
their shoulders in a two-handed carrying pose. At the first sample the right
hand is approximately 0.22 m below and 0.42 m forward of its upper-arm joint;
the left hand is 0.24 m below and 0.41 m forward. At quarter-cycle the hands
are about 0.31 m below and 0.36 m forward. These are glTF coordinates, where
Y is up and the source character faces approximately +Z. For our spear-and-
shield unit, this is a **locomotion donor**, not a ready-made equipment pose:
retarget the whole body, then adapt both arms, grip, spear orientation, and
shield clearance without disturbing the stride. Although endpoint poses match,
their velocities differ, especially at the feet; inspect the playback seam.
