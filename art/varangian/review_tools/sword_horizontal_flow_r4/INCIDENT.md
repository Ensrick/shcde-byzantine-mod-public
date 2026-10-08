# Horizontal sword timing discontinuity, 2026-10-07

RESOLVED at complete-motion 3D source review, 2026-10-07. "Excellent! Next?" accepts R7 proposal `d61722fe`, scene SHA-256 `f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520`. No sprite export, installation or live acceptance is claimed. Historical failure evidence follows. Author report on R3: "It's not smooth, and there's a weird slowdown, and then speed up. It's discontinuous". Failed proposal commit `e51f6cfd`, complete scene SHA-256 `14d20a73dd4526ac5c03fc3a7711973d5ebd3a17269124ea25718fe449fb4855`. This is a 3D review failure; R3 was never exported or installed. Its scene, native cloak and three complete previews remain preserved in their existing round.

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

## Continued pace rejection, 2026-10-07

R4 continuity feedback was "Smoother now, looks slow". R5 `79fd8a06` applied uniform1.5x timing and fresh cloth; complete scene SHA-256 `8fd3f79111fa93225aa49939d318e82b476293fd460119fe46e09c2ee922eadc`. The author then reported "It looks slow". This is FAILED 3D pace review; source was never exported or installed. Its original91-frame30fps previews and saved receipts remain preserved. Actual active motion still lasts2.444seconds. Prior tests verified timing fidelity, accelerating delivery and absence of sustained recovery stalls; they did not establish the author's desired overall pace.

The separate [R6 speed correction](../sword_horizontal_speed_r6/README.md) proposes twice R5 speed, preserving the identical complete body/prop path and using a fresh native cloak solve. Its active motion lasts1.222seconds; native30fps remains unchanged. Complete motion, equipment and final frame-bank review are still required. A shorter measured duration is verification of the retime, not proof of a successful subjective correction. The author must assess the new complete preview; this incident remains OPEN.

## Whole-body drive correction, 2026-10-07

R6 `210bbf5c`, complete scene SHA-256 `b60baf19ab51eba5f27b52ec604b4435d69744dad53607012a62e2e33824dcf0`, received "Seems a bit odd. Can you have him step into it more and use his shoulders". This is FAILED complete-motion 3D review; the earlier speed change is not full approval. Its scene and complete previews remain preserved, with no exported or installed version. Native source inspection shows roughly39cm right-foot travel and the foot mostly arriving during preparation. The earlier fidelity tests deliberately preserved this body path; they could not establish the requested committed step/shoulder contribution.

The [R7 whole-body candidate](../sword_body_drive_r7/README.md) retains R6 timing but extends the passing step, transfers weight forward and distributes stronger yaw through pelvis/spine. It reconstructs reachable fixed-length legs with the source knee plane, keeps the lead footprint stable and preserves native arm/wrist/finger local motion and rigid equipment. Actual reopened foot/sole/stride/shoulder measurements, full equipped checks, accelerating aligned blade trajectory, fresh native cloth and complete multi-angle action review are required. Measured effect is separate from naturalness and author acceptance. This incident and U-VAR-01 remain OPEN.

## Complete source acceptance, 2026-10-07

The author accepted all three complete native R7 MP4s: "Excellent! Next?". This resolves the source-motion timing, pace and whole-body drive corrections described above. Saved checks, actual equipment samples, fresh native cloth and full-frame visual review are in the R7 receipt. Earlier rejected rounds remain preserved. The overhead approval remains separate and unchanged; U-VAR-01 stays open for the remaining action set.
