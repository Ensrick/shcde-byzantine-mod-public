# Icon Bearer: native cloak return before attack completion

Author: “That's good, that's fine. The cloak doesn't return to rest before the
animation completes you might have to slow it down and then speed it up in-game
so the animation is fast.”

The R6 complete swing motion is accepted. Preserve it, equipment, original
fingers and mounts. This new round changes the source clock and native cloth
inputs; no pose, appearance or installed game changes.

Current R11 is **PROPOSED 3D**, with its local settling gate still **RED**.
The much closer rest shape is reviewable, not a claim of verified settling.
The fresh cape force envelope changes headwind during recovery; the body,
grips and independently simulated banners remain preserved. No new cloth
approval, frozen export or installed change is implied.

| Requirement | Evidence / gate |
|---|---|
| Same accepted whole-body path and grasp | Complete mapped native-pose, independent clasp and weapon comparison; saved equipped audit. |
| Cloth can settle by actual last attack frame | Actual rendered cape positions, boundary geometry/velocity measurements and first/last seam preview. No extra rest tail hidden outside the action. |
| Attack remains fast | R10 original phase time retained:1.225 seconds of active body motion. Early native driving time is9x slower and late recovery48x slower, inverted in the fast preview. Original settled hold excluded. No additional standing pause. |
| Natural native cloth | Fresh complete bake against current equipment, same gravity/wind/air damping; no filtering or forced cloth return. |
| Protect accepted work | R6 and R4 body remain hash-pinned; own separate folder. No sprite/runtime/game writes. |

R6 baseline seam was363.07 mm RMS /1076.82 mm maximum at nominal active
recovery121.6667, despite visually returning later in the preview-only tail.
The new source uses a longer standing pre-roll too, so entry is compared to
settled cloth rather than an initialization transient. Hypothesis: slower native
driving motion will reduce cloth lag enough to settle within body recovery.
This is not proven until the saved geometry and intended-speed preview pass.

R7/R8/R9 fail the unchanged endpoint guard and remain preserved. R10 keeps the
same exact body path but gives native cloth more time during late recovery.
The actual first fully returned saved source pose121.75 maps to native919.
The cape gate and preview stop there. Frame952 is only the original held
segment's diagnostic endpoint; the simulated tail to997 cannot become a wait.
