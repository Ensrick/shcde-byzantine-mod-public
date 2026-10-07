# Horizontal sword timing discontinuity, 2026-10-07

OPEN, corrected source review pending. Author report on R3: "It's not smooth, and there's a weird slowdown, and then speed up. It's discontinuous". Failed proposal commit `e51f6cfd`, complete scene SHA-256 `14d20a73dd4526ac5c03fc3a7711973d5ebd3a17269124ea25718fe449fb4855`. This is a 3D review failure; R3 was never exported or installed. Its scene, native cloak and three complete previews remain preserved in their existing round.

| Requirement | Correction / acceptance evidence |
|---|---|
| Smooth complete preparation, cut, follow-through and recovery | Review all phases from three production camera angles; author's verdict remains necessary |
| Delivered cut accelerates and exceeds preparation speed | Actual saved-scene tip trajectory and speed through the entire action, including joins |
| No extended-pose stall then recovery surge | Same saved-pose regression is RED on R3; run on R4 without changing thresholds |
| Protect current actor, fitted shield, original fingers and rigid grasp | Protected mesh hashes, finger bases, rigid mounts, complete equipped surface samples and visual review |
| Preserve approved overhead | Separate candidate only; never write the approved overhead scene or action |
| Cloak follows corrected motion | Fresh native cloth with actual colliders; inspect complete visible garment sequence |
| No implicit approval or deployment | Candidate stays PROPOSED; source approval, sprite export, installation and live acceptance remain separate |

Observed failure: saved R3 tip nearly stops below 0.5m/s at native80.5–88.25, then reaches13.215m/s during recovery. Biggest quarter-frame speed change in follow-through/recovery is4.616m/s. The original R1 follow-through timing exponentially decays over12frames, then switches to a separately uniform source recovery. R2 and R3 retained this slow tail and subsequent surge. R3's quarter-frame scalar join smoothing did not remove the sustained stall. Earlier tests compared delivery thirds and windup speed; they missed the full recovery timing. These source timing defects reproduce the author's symptom; numerical evidence alone does not prove every visible cause.

Production path: preserved native body pose path -> whole-action phase scheduler -> synchronized bone and rigid-prop bake -> fresh native cloth -> saved-scene measurements and equipped checks -> production Cycles integer-frame bank -> quantized native30fps preview. The new scheduler measures whole path distance with a small major-bone angular term so a stationary hand cannot skip moving body parts. One continuous distance-speed schedule replaces independently spliced phase rates. Endpoints have zero speed; follow-through slows to a continuing recovery rate, which fades into guard.

`continuity.py` reads the bounded saved-pose observations bound to the rejected scene hash and reproduces RED before editing. `audit_motion.py` applies the identical pause/restart diagnostic to the actual saved candidate, not a mock scheduler. Full motion rows, tip speed changes, bone movement neighborhoods, original guard, fingers, rigid mounts and sampled equipment contacts are separate receipts. The pause regression cannot certify full-body smoothness, anatomy, continuous collision or gameplay cadence. There are no startup, save, ABI, installer or runtime changes in this source-only correction.

Reviewer: Sol (ChatGPT Codex), self-audit, not an independent review. The acceptance matrix, regression results, complete frame inspection and candidate hashes are recorded in this round. Keep this incident open until the author accepts the corrected complete action. Original scenes provide rollback; no installation needs rollback.
