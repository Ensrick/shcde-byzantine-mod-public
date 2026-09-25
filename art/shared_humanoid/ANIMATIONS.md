# Free Standard animation inventory

The included [Quaternius Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html) `UAL1_Standard.glb` contains **43 actions**. The library advertises more actions across its other versions; this list is the exact free Standard file included in this repository. Matching bone names alone do not make an action usable on the Peasant rig: actions need rotation retargeting and visual checks for feet, hands, cloth, and equipment.

The shared starter saves retargeted `Idle_Loop` and `Walk_Loop`, two project-authored upright posture variants, and a soldier-style idle with straight, forward-facing legs, close parallel feet, and a level gaze. The soldier idle is the default; the earlier actions remain for comparison. Its walk is still the upright walk, with no soldier-specific leg changes. The stock standing candidates were rendered on the same tunic body: `Idle_Loop` bends forward, `Idle_Torch_Loop` raises the right hand but is not a neutral pose, and `Sword_Idle` crouches deeper. There is **no spear or shield action** in this free file.

| Group | Exact source action names |
| --- | --- |
| Standing and stationary | `A_TPose`, `Crouch_Idle_Loop`, `Driving_Loop`, `Idle_Loop`, `Idle_Talking_Loop`, `Idle_Torch_Loop`, `Pistol_Idle_Loop`, `Sitting_Idle_Loop`, `Sitting_Talking_Loop`, `Spell_Simple_Idle_Loop`, `Swim_Idle_Loop`, `Sword_Idle` |
| Movement | `Crouch_Fwd_Loop`, `Jog_Fwd_Loop`, `Jump_Land`, `Jump_Loop`, `Jump_Start`, `Roll`, `Sprint_Loop`, `Swim_Fwd_Loop`, `Walk_Formal_Loop`, `Walk_Loop` |
| Combat and reactions | `Death01`, `Hit_Chest`, `Hit_Head`, `Pistol_Aim_Down`, `Pistol_Aim_Neutral`, `Pistol_Aim_Up`, `Pistol_Reload`, `Pistol_Shoot`, `Punch_Cross`, `Punch_Jab`, `Spell_Simple_Shoot`, `Sword_Attack` |
| Interactions and other | `Dance_Loop`, `Fixing_Kneeling`, `Interact`, `PickUp_Table`, `Push_Loop`, `Sitting_Enter`, `Sitting_Exit`, `Spell_Simple_Enter`, `Spell_Simple_Exit` |

These are source actions, not 43 finished animations for any future unit. A unit-specific idle, equipment carry, attack, block, hit, and death need separate implementation and QA.
