# Vanguard R112: two-javelin throw

Preserve the author-approved complete R111 throw and its current appearance.
This is an ammunition-kit derivative, not a new animation: hide only spare C,
retain the right-hand javelin and spare B in the original accepted grasp.
Do not deform hands or move any equipment to close an unused grip.

Source: `../javelin_arm_plane_r111/approval.json`, scene hash
`cd4b140b7d0323e71bb561d434259a933f77036cf98c43b221f113be9a22a250`.
Human animation provenance remains the Quaternius CC0 UAL2 OverhandThrow
adaptation documented in R111; no new donor or joint edits.

Build a separate scene, reopen both inputs and verify all curves, geometry,
material nodes, rig/object transforms and sampled visible-body/equipment motion.
The only visual difference is that spare C is hidden. Its existing animated
visibility overrides a static flag, so copy its action and make only its
`hide_render` keys True. Keep every transform curve and original action.
Verify original active body/equipment curves and the inactive action-name
inventory; avoid rehashing hundreds of unrelated archived donor clips.
Review the complete material throw from front-quarter and throwing-arm side.
Original timing/release stays unchanged; native phase mapping remains open.

Run `build.py`, `verify.py`, then `render.py` with a view argument using the
headless R70 runner. Compose using bundled Python. Heavy scenes and frames are
in `D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-count2-r112`.
No native migration, sprite export, installation or game launch.
