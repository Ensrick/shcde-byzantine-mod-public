# Varangian horizontal sword: delivery faster than windup R3

PROPOSED; author verdict pending. R2 proposal90f1cefb is superseded after the author corrected: "The swing motion is slower than the windup." R2's isolated late peak was not enough: most of its delivery crept forward before a short fast finish. No approval is inferred. Approved overhead R4 remains protected.

Input is the exact complete equipped R2 scene, SHA-256 `f664988593d144f6cab1e7b952ce524716d095ba261b751ea4bf832fe6ed24df`. Motion provenance remains the approved Icon Bearer R82 correction and installed CC0 UAL2 sword/recovery, recorded in R1. This is a local timing correction on the actual Varangian, with no replacement donor or actor.

Keep R2's already smoothed native body trajectory, its fitted kit, original fingers and rigid mounts. Extend preparation25–61 to25–69. Shorten delivery61–73 to69–77 and replace its long creeping lead-in with measured sword-tip arc distance scheduled by `.15*u+.85*u*u`. Source follow-through73–85 becomes77–89; complete recovery85–121 becomes89–125, then settle125–149. Filter the scalar time map around joins over0.25nativeframes, not the body poses or cloth. Reconstruct complete native bone poses with sign-compatible quaternion interpolation and rigidly remount every prop. Bake0.25nativeframes, protecting the exact initial/final guard. This is kinematic retiming, not impact physics.

Body-only measurements compare actual preparation and delivered movement, not just the late peak: prep mean4.504m/s, prep peak8.232; delivery mean13.811m/s, with increasing thirds6.697/14.190/21.294. Delivery median exceeds the whole prep peak; delivery mean exceeds twice prep mean. Delivered peak25.323; maximum blade-plane error4.396degrees, actual tip height1.162–1.247m, guard basis recovery2.31e-07. These are numerical observations; visual timing awaits the author.

Fresh149-frame native Cloth uses the two actual visible R2 cloak objects, sewn-neck pins, gravity, self-collision and enabled body/head/helmet/weapon/shield Collision modifiers. Freeze native display samples and disable colliders for rendering. R2's frozen cloth is never retimed into this candidate. Complete production Cycles views use the same camera angles, lighting/materials and native30fps, on a320px review canvas.

Reproduce serially with headless Blender4.4, two threads, BelowNormal: `build.py`, `audit_motion.py`, `equipment_probe.py`, `cloth.py`, saved-scene `audit_motion.py`, `review.py -- check`, `review.py`, then bundled Python/Pillow `package.py`. Use a fresh generated output directory. Generated files are in `art/varangian/review/sword_horizontal_power_r3/`; frozen portable receipts are here. No source scene is rewritten, no sprites exported or installed, and no game launched.

Checks cover original mesh hashes, original finger bases, rigid mounts, sampled equipped surface crossings, actual tip velocity/alignment and original guard recovery. Coverage is sampled; it is not continuous collision, containment, universal anatomical limits or all-garment certification. Cloth contacts receive complete visual phase review.

## Final saved-scene checks

Candidate SHA-256 `14d20a73dd4526ac5c03fc3a7711973d5ebd3a17269124ea25718fe449fb4855`. Reopened497quarter-frame observations reproduce the body timing/alignment values above. Delivery median13.931m/s exceeds the preparation peak8.232m/s; the first delivery third6.697m/s also exceeds mean preparation4.504m/s. Thus the comparison covers typical delivered motion as well as its final peak.

Reopened249half-frame poses preserve the protected mesh hashes, original finger bases (maximum error9.69e-07) and rigid mounts (2.81e-05). Largest half-frame bone rotation19.23degrees is in native76.5–77.0, at the delivery/follow-through join. All125equipped integer-frame samples clear sword/shield, both props/head/helmet and sword/legs/feet. Other sword/skin/armor surface contacts are all nearest hand_r and within12.09cm of its wrist, localizing handle/grip contacts. These observations do not certify universal joint limits or continuous collision.

## Complete visual review

Opened all125rendered native phases in each quarter, side and game-camera view, split into five readable sheets per view. Coverage includes preparation, accelerated delivery, the largest-movement neighborhood around native76–77, full follow-through/recovery and garment settling. The blade keeps the inherited cutting plane and grasp, and no evident new prop/head/shield crossing or detached cloak was observed in the complete bank. Frame-sequence inspection and encoded timing are not real-time playback or author approval.

Each complete GIF decodes to125frames and4.23seconds, including the final0.1second review hold; native30fps quantized to30/30/40ms GIF durations. All three files are under1.3MiB and bound to the final scene by `media_receipt.json`. The quarter and side previews were shown while the remaining views rendered; the final package includes all three. Author verdict remains pending.
