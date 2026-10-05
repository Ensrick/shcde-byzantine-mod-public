# Vanguard hand-off to Claude — 2026-10-05

The author ended this session: **“prepare a hand-off claude doc, we're done for now.”**
This is a Vanguard hand-off, not a claim that the unit is finished or installed.
Other units have their own owners and hand-offs. Preserve their work in this shared checkout.

## Start here

1. Read root `CONVENTIONS.md`, applicable `AGENTS.md`, and `art/reference_workflow/RUNBOOK.md`.
2. Read [APPROVALS.md](APPROVALS.md), [CURRENT_REVIEW.json](animation_review/CURRENT_REVIEW.json), and [GAME_STATE_CHECKLIST.md](animation_review/GAME_STATE_CHECKLIST.md).
3. The latest complete preview is **R95 arrow death, PROPOSED / pending author review**. The author has not approved it. Its source/scripts/receipts were committed at **d2a2fdad**.
4. Wait for the author's next direction or verdict before proceeding with changes. Continue one correction/action at a time and show complete multi-angle motion before sprite export or installation.

The historical queue in `animation_review/README.md` is superseded by the game-state checklist. Do not infer remaining work from old drafts, stale workbench routes, or installed legacy sprites.

## R95: exact candidate awaiting review

- Scene: `D:/Codex-art-work/shcde-byzantine-mod/vanguard-arrow-death-r95/controlled_drop/quaternion_bake/shield_clearance/settled/vanguard_arrow_death_r95.blend`
- SHA-256: `ea1799dbfacd0f7396c207389652b8ac3c39f7694b07050e11e6c7405abab5e4`
- Rig: `Vanguard_R73_Original_Motion_Review_Rig` (66-bone FK review rig).
- Action: `Vanguard_R95_Guided_Bullet_Arrow_Death`.
- Timeline: frames 0–112 at 30 fps; body source ends at 82, followed by corpse hold.
- Source appearance/carry pose: approved R90 scene, frame 1. Original hands, current scale armor, helmet, materials and weapon assets are preserved.
- This reviews the **sword/shield kit only**. It does not approve javelin-count kits.
- No sprite atlas, runtime changes, game launch or installation occurred in this round.

Final previews, all under the scene's sibling `review/` directory:

- `vanguard_arrow_death_front_quarter_r95.gif`
- `vanguard_arrow_death_side_r95.gif`
- `vanguard_arrow_death_rear_quarter_r95.gif`

Each GIF has 24 decoded phases and a final review hold (3.03 seconds total). Returning from corpse to standing is GIF looping, not an authored transition. All nine phase sheets (`qa_<view>_1.jpg` through `_3.jpg`) were inspected. Tool verification inspected phase sheets and decoded pixels/durations; do not describe that as a human verdict or full-speed playback approval.

### What was actually built

The body reuses the existing Hoplite R2 guided Bullet arrow-death bake, whose onset derives from Quaternius UAL1 `Death01` (CC0). Recorded rest matrices match exactly. Carry arms blend into the fall over physical frames 0–12. **The body was not newly simulated.** Sword/shield drops were newly simulated with Blender Bullet, then guided outward/flat to avoid foot contact and repeated rocking. Body/equipment collision response is disabled, so explicit equipped checks remain necessary.

Death-only equipment copies share the original mesh/material assets; mounted originals remain intact and are hidden during this action. The sheath copy rotates about its upper belt anchor for floor clearance. A 44 cm chest arrow embeds 8.5 cm into the actual scale cuirass. A small dark blood pool appears late. Existing game death sounds are retained.

Reproduction and evidence: [R95 README](animation_review/death_arrow_r95/README.md), [manifest](animation_review/death_arrow_r95/manifest.json), `saved_checks.json`, `preservation.json`, `media_review.json`, and camera/view receipts in that folder. Workbench case: `art/reference_workflow/cases/vanguard-arrow-death-r95/`.

### Checks and limits

- 169 visible-floor samples, including half-frame impact samples and held poses; minimum clearance about 2.51 mm.
- Original finger-local maximum error: 0. Original mesh/UV/weights/materials/images/hierarchy and native rest rig preserved against R90.
- Corpse-hold matrix error about `5.36e-7`.
- Zero checked released sword/shield surface intersections after frame 14 at native phases against named armor, helmet, arms, legs and feet.
- This is not a continuous collision certificate or universal anatomical proof. Generic preservation checks exclude posed transforms/actions and modifier/constraint graphs. Eight-facing export, native rig migration and in-game acceptance remain pending.

### Do not use earlier R95 passes

Only the nested **settled** scene above is current. Earlier scenes are retained as rejected diagnostics:

1. Initial drop inherited arm rotation and launched the sword; sheath penetrated the floor.
2. Controlled copies received quaternion curves while still in XYZ mode, so saved playback ignored their intended rotations. This was an actual playback bug. Constructors and verifier now assert QUATERNION.
3. Rotation-fixed drops still crossed the falling feet at four native phases.
4. Outward-guided shield passed numeric checks but rocked excessively in complete visual review; the final post-impact settle fixes that.

Always reopen the actual saved scene. Intended builder matrices and a passing contact report alone are insufficient.

## Protected complete approvals

These scenes are approved 3D motion references; approval does **not** mean rendered, installed or accepted in game.

| Motion | Exact scene under `D:/Codex-art-work/shcde-byzantine-mod/` | Author verdict |
|---|---|---|
| R90 walk | `vanguard-walk-r90/vanguard_walk_r90.blend` | “Good! Next!” |
| R92 sprint (not jog) | `vanguard-sprint-guard-r92/vanguard_sprint_guard_r92.blend` | “That's good. Next animation” |
| R94 ladder climb, lowered/free left shoulder | `vanguard-ladder-arm-r94/dense_curve_preserved/vanguard_ladder_arm_r94.blend` | “Excellent! What else do we need?” |

Hashes:

- R90: `2cac4251c9b721ff5b3c0b2d2e6630defc28c939473f43550f6fe5eead5c600d`
- R92: `83eed1e2e9a8df758afa9ddfd294ced5f55f33ff1c06c76c58e53947a2b69e17`
- R94: `45e29d189196e2fb5a9c8399610edbecef24d7e43e57094b263ee94473f48c9b`

Actions respectively: `Vanguard_R90_Approved_Elbow_Down_Walk`, `Vanguard_R92_Upright_Guarded_Sprint`, `Vanguard_R94_Lower_Free_Left_Shoulder_Climb`.
R94 is 1–289 at 60 fps / 4.8 seconds / two rungs. The height reset in its looping preview is not a transition. Source legs/right arm/root/torso/head/timing/equipment were retained; original fingers untouched. Reverse climbing and native cadence still need review. R94 approval is recorded in commit `0c3627a3` and its round receipt.

Other approvals are recorded in CURRENT_REVIEW and the relevant round folders:

- R37 relaxed look-around, R48 combat guard.
- R49 thrust: author requested less delay between phases and one continuous movement on integration.
- R53 overhead strike and later R69 powered passing horizontal cut.
- R84 overhand javelin throw with backstep → forward step, peak motion at release; R85 shield-wrist/spare fitting correction. Preserve the approved throw; count-kit/export mapping remains separate.

Do not silently replace approved appearance with an older scene while copying an action. Use exact per-action receipts and the current appearance source.

## Remaining work, after the next author verdict

Use GAME_STATE_CHECKLIST for the complete native mapping and distinguish **legacy coverage**, **current-model approval**, **render**, **install**, and **in-game acceptance**.

1. R95 arrow-death verdict/correction first; preserve the complete accepted portions if the author asks for a local fix.
2. Current-model backward-without-arrow and forward death review (legacy exports exist).
3. Equipped javelin movement/idle/count-kit clearance and palm-socket checks. Sword-kit walk/sprint approval does not approve every kit.
4. Resolve alert/relaxed routing and which approved sword attacks occupy the carrier's two melee blocks; preserve requested thrust timing.
5. Correct victory and digging sources: **R70/R71 transfers were rejected**. The author disputed that they were the current Hoplite actions; lower legs and arms were wrong. Reconcile with the Hoplite owner/source before transferring. R72 elbow diagnostics are not approval.
6. Current-model pitch scoop; reverse climb and native phase/cadence checks.
7. Native-control bake, full eight-facing sprite review with model-driven team masks and shadows, frozen export inputs, scoped atlas build, installation receipt/rollback, then author game QA.

Do not invent another animation from the old queue. The author explicitly rejected “ladder fall” as the next task. Mapped state 112 already has legacy ladder-loss-death coverage; preserve it rather than scheduling new authoring without direction. Corpse fade holds an existing final frame. Native celebrate reuses idle loop A; a separate developer cheer needs explicit routing, not a newly assumed native block. **No new melee/arrow death recordings are needed.** Ammo/depot/hold-fire logic is a separate runtime scope.

## Tools, preservation and collaboration

- Headless Blender only: `C:/Program Files/Blender Foundation/Blender 4.4/blender.exe`.
- Python: `C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`.
- Existing runner: `art/vanguard/animation_review/victory_dig_r70/run.ps1`. Its historical filename does not select a rejected R70 action. Follow R95 README for serial script order and actual manifest paths.
- Heavy scenes/frames live on D:. C: had only about 0.7 GiB free during the final round. Avoid unnecessary copies/renders onto C:.
- `.blend` scenes and rendered media are not in Git. A clone alone is insufficient; these exact D: inputs are present on this host. For another machine, transfer the required source scenes/media with their manifests and source-license records.
- Active review rig is the 66-bone FK rig. Original 70-bone guarded `Shared_Humanoid_CC0_Rig` is preserved/inactive. Do not treat a stale route as evidence that native-control migration is complete.
- Preserve original fists/finger locals, bone lengths and scales. Use identified palm sockets, coupled limb targets, appropriate elbow direction and complete-body source motion. Do not repair weapon placement by deforming fingers or twisting a wrist/shoulder into an impossible pose.
- Team masks belong to model materials/render passes, not hand-painted sprite masks. Keep accepted texture and metal details when moving actions.
- Several chats edit this checkout. Read status for each target before editing, never stage/revert unrelated work, and commit explicit paths only. Do not rewrite shared ledgers wholesale.
- This hand-off performs no deployment and authorizes no desktop control or game launch. The user is finished for now.

