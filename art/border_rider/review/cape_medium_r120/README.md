# R120 cape and round shield: raised medium thrust

PROPOSED, author review pending. R119 was too low for medium; this action
uses a near-level shaft while preserving recoil and complete recovery.
No sprite export, installation, game launch or attack-rate change.

[Complete seven-view playback](medium_seven_views.mp4) includes the sprite
camera and six surrounding angles, repeated three times at native 30 fps.
[Matched height comparison](medium_vs_r119.jpg) uses the same camera and
extension phase. The close arm evidence is in
[the motion review](../medium_stab_r120/README.md).

## Cloth evidence

Approved R92 mantle pattern and native collision setup, wind/noise/pressure off.
90 settling frames plus six 60-frame cycles: 451 raw samples. Existing 13-cm
input fitting allowance retained; actual input fitting 12.46 cm, neckline
4.63 cm. Fresh raw and loop audits preserve 21 display geometries/materials/UVs
and verify 13 enabled colliders.

Cycle 3 selected. Explicit adjacent-cycle 3D fit, not raw
physics or bitmap interpolation: maximum displacement
10.36 cm; pins and loop seam zero. Raw last-cycle
peak contact counts {'armor': 140, 'arms': 0, 'horse': 0, 'quiver': 0, 'spear': 0, 'shield': 0}; fitted loop {'armor': 52, 'arms': 0, 'horse': 0, 'spear': 0, 'quiver': 0, 'shield': 0}.
Residual armor triangle intersections are disclosed, not called clear.
Arms, horse, spear, quiver and shield remain clear in sampled checks.
Numerical checks do not certify visual quality.

## Reproduce

From repository root with hidden headless Blender 4.4:

1. run_blender.ps1 (art/varangian/gear/) on protected R46 source scene with
   build_medium_stab_r120.py and --checks-only.
2. Fresh-file audit with verify_medium_stab_r120.py; apply shield_swap_r117.py
   to save Border_Rider_Medium_Stab_R120_Round_Shield.blend.
3. run_cape_action.ps1 -Shot medium_shot -Folder cape_medium_r120
   -Baked <round-shield scene> -SpearInHand -FitLimit 0.13.
4. render_medium_views_r120.py on medium_loop_fit.blend, arguments
   medium_loop,cape_medium_r120; then compose_medium_views_r120.py.
5. render_arm_proof_r120.py on round-shield motion scene for diagnostic views
   only (shield hidden, cape absent, pose unchanged).

Recipe scripts live in art/border_rider/candidates/shared_mount/. Large scene
and cache files stay in ignored _work; cape junction scratch is on this host's
D:/CodexArtReviews/border_rider_review_scratch/cape_medium_r120. A clean clone
needs protected source scenes and rebuilt/transferred scratch. New receipts
are normalized to repository-relative paths with hash dependencies recomputed
after media generation; no native scene/cache/render bytes altered.

Next gate: author verdict on medium height and full motion. High-target action
and native attack-pair/target-height integration remain separate work.

After generation, compact_receipt_r120.py keeps the full sampled motion
proof hash-linked in ignored scratch. verify_medium_stab_r120.py accepts
original or compact receipts and verifies the proof before use. Run
compose_proof_r120.py to rebuild native arm sheets and height comparison.
See manifest.json for measured, partial and deferred gates; armor
intersection gate remains failed and disclosed.
