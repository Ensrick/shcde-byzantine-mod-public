# Lord R16 close-back cloak remake

PROPOSED static shape review, 2026-10-10. No sprite export or game installation.
The author's request: "Excellent! Now remake the cloak so it doesn't stick out
from his back." R15 head/helmet approval is recorded separately; it does not
approve every action or collision on the complete outfit.

Protected source:
C:/CodexArtBackups/lord-varangian/head_fit_r15/v4/Lord_Head_Fit_R15.blend
SHA256 a0f2bc2a275054f3b9ad5a2afb2c1b047ba3d7bc2673615c1ec5c3b1e72dc96a.
Review pose: original frame 660. Candidate:
C:/CodexArtBackups/lord-varangian/cloak_drape_r16/v1/Lord_Cloak_Drape_R16.blend.

## What changed

A new connected open-front shoulder mantle and hanging back sheet replaces the
visible old cloak. Its shoulder flare transitions into a near-vertical back
panel, rather than retaining the old raised rear shape. It uses 1,073 vertices,
1,008 quads, mapped UVs, 2mm thickness and the original team-colour material.
The original cloak remains preserved and hidden in the candidate.

The new panel was fitted against actual visible evaluated body/armor surfaces,
then settled with native Blender Cloth for 100 frames in a separate static scene.
The 37 neckline anchors remain fixed. Gravity is on; wind and noise are off.
The actual frozen body/armor/helmet surfaces are active collision geometry.
The raw 100-frame archive is retained in native_static_drape.npz. The final frame
was imported into a freshly reopened approved R15 model, so no temporary frozen
rig or altered animation is accidentally promoted into the model.

The candidate has a chest-bone attachment for model review. This is NOT a
completed moving-action cloth bake. Rebuild the new garment's moving-action
physics after shape approval; retain the author's requested steady headwind for
walking/attacks, without adding random noise. Do not restart the rejected old
R14 death-cloak experiments or reapply their raw fitted-display shortcuts.

## Actual checks and limitations

The saved native replay error is 0.2755 micrometres. Twenty-two displayed actor
parts and all three clasp parts are unchanged at the review pose. No raw cloth
self-intersections between nonadjacent triangles were found. The grid is a
connected manifold patch with its intentional 128-edge outer/neck boundary.
Neckline target error is zero in the native solve.

The old rear extent is 0.321861m; the actual new 2mm shell reaches 0.240597m,
about 81mm closer. Front, side and rear production-shader renders were opened
and reviewed. Original head, helmet, body pose, armor, weapon and clasp remain.

The actual thick shell still intersects covered surfaces: 8 Quaternius coat,
3 donor padding and 54 lower/rear helmet triangle pairs. These are recorded,
not declared a universal collision pass. The new garment still requires
attachment/contact refinement and separate motion coverage before export.
There is no author verdict on this new cloak yet; no game acceptance implied.

## Reproduce

Blender 4.4 headless, two CPU threads. Run build_v1.py on the protected R15 scene
through art/lord/animation_review/run_review.ps1, mode static_drape. Then run
audit.py on the saved R16 candidate, mode static_audit. The recipe asserts the
source hash and checks the protected displayed actor after reopening it.
The isolated static simulation has a 450-second bound. It does not move the
original actor or edit its original action keys. The renderer uses the usual
sprite lighting and a separate red preview tint AFTER saving the model.

Outputs are under C:/CodexArtBackups/lord-varangian/cloak_drape_r16/v1.
Front/side/rear PNGs are also in Downloads/Lord_Cloak_Drape_R16. Report JSONs
are mirrored here; raw native data and original source scenes remain in the
backup workspace. Saved SHA256s are in report.json and saved_audit.json.
