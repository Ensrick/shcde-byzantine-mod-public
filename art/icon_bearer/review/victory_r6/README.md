# Icon Bearer cheer: synchronized vigorous accents

Author direction, 2026-10-07: “A little more vim and vigor, more motion
jerking”; “Both hands act together, not one then the other.”

This is a local correction of the complete R5 two-raise action, not another
animation or a change to the model. R5 remains frozen at
[its historical authority](../victory_r1/CURRENT.json), scene SHA256
`93372ba59bebfba7d76a573e9b3432f8f9d3088e53afe9046cb88e18ed29b4e1`.
The source appearance and original local palms/fingers, meshes, rig, equipment,
materials, planted feet and existing approved actions remain protected.

## Failure review

The original R5 used the donor wrist height for the sword and a separate sine
clock for the supporting arm. The visible sword/standard peaks were **7 and14
frames apart**; standard tilts were7.49/10.11deg. The actual saved-action
reproducer `check_synchronization.py` records this as RED, as expected.

The first correction, retained as local `icon_bearer_victory_r6`, uses a shared
pulse and stronger chest motion. It still fails: inherited chest rotation moves
the standard's world-direction peaks **5 and10 frames** away from the sword.
This candidate was not baked, exported, installed or presented as successful.

The narrow correction in R7 keeps the standard arm's shoulder attached to the
moving torso, but controls its global direction from the same pulse as the sword.
Its existing elbow, wrist and fingers remain unchanged locally. This avoids
undoing body motion or sliding either prop through its palm mount.

## Acceptance and coverage

| Requirement | Evidence/gate |
|---|---|
| Both arms accent the same two cheers | Actual saved-action peak offsets <=2frames, then full multi-angle review |
| More vigor, deliberate sharp accents | Complete C1 source retiming; deeper intermediate dip, larger standard tilt and torso participation; author verdict |
| Preserve both grips, lengths, fingers, feet, model | Saved-scene half-frame checks, original mesh/bind fingerprints and equipped visual review |
| No pole through floor, no blade through body | Original floor regression and evaluated equipped triangle contacts |
| Cloth responds to new force and settles | Fresh four-cloth native simulation, complete motion plus settling review; no reused R5 caches |
| Keep game safe while reviewing | No sprite export, runtime edits, installation or desktop/game use |

Human-authored reference remains the original Kay Lousberg CC0 KayKit Knight
`Cheer`, source0–50: two raises plus full recovery. Source/hash/license and the
previous complete donor audition are recorded in `body_receipt.json`. Uniform
R5 timing is replaced by monotone Hermite knots (destination/source):
`0/0,16/10,34/20,48/30,90/50`. No channels are omitted by direct assignment
of the incompatible donor rig.

This is a self-review, not an independent review or clinical ROM certification.
Numerical synchronization and contact samples cannot certify natural-looking
motion. Author 3D approval, all eight sprite facings/masks, an exact-GM209
developer Cheer route and in-game acceptance remain separate stages. Native
Healer state7 is healing and must not be repurposed.

## Reproduce

Use Blender4.4 through `art/varangian/gear/run_blender.ps1`, with headless source
`REVIEW_ROOT/icon_bearer_cape_r85w/icon_bearer_cape_r85w_LOCAL.blend`.
`REVIEW_ROOT` is the local archive linked by `art/icon_bearer/final_scenes`.

1. `build_victory.py --source SOURCE --out NEW_VERSIONED_OUTPUT`
2. On saved INPUT, run `check_synchronization.py --report OUTPUT/sync_candidate.json --expect PASS` and `check_pole_floor.py`.
3. On INPUT, `bake_cloth.py --physics-reference=REVIEW_ROOT/icon_bearer_free_cloth_r83f/physics_receipt.json --cape-sleeve-colliders --cape-scabbard-collider --ground-collider --settle-drag --settle-cape-only`.
4. On LOCAL, rerun synchronization and `audit_victory.py`; render using `render_victory.py --out OUTPUT/frames`.
5. `compose_media.py --frames OUTPUT/frames --out REVIEW_MEDIA`, then inspect every decoded angle and recovery before recording a current proposal.

The frozen LOCAL scene must stay beside its matching cache directory. No
post-bake projection, pose blending or cloth filtering is authorized by this
correction. Never overwrite a previous candidate or its reports.

## Current review: R7, PROPOSED_3D

[Current authority](CURRENT.json), [four-view clip](media/victory_review.mp4)
and [same-clock before/after](media/victory_before_after.mp4). The local saved
scene SHA256 is
`06a336f4fa73cf26c52f387c3fefdfa3fc0b92fb3394ab7d4372fe7687f8f972`.
Both saved sword/standard peaks coincide atframes101 and133, with13.744deg
standard tilt at each. The prior R5 offsets were7/14frames; initialR6 was5/10.
The frozen final scene independently reproduces the R7 result.

271 half-frame motion probes and70 equipped contact poses cover the complete
gesture and1.5s settling. The32 protected meshes/rest rig, native lengths,
finger bases, palm prop mounts and planted foot matrices are preserved. Sampled
blade/body/equipment/cape and banner/helmet intersections are zero. The pole
stays within0.000241mm of the original floor baseline. These are sampled
regression results, not a continuous-collision or anatomy certification.

There is still a small cape/right brown shoulder-padding overlap at the sewn
neckline. All92 rendered triangle pairs have at least one pinned seam corner;
raw fabric crossings also occur in four peak-neighborhood poses. This is
localized near the right shoulder, not silently labeled collision-free.
The production views have been self-reviewed, including all69 decoded phases
in each of four angles. Both MP4s decode136 frames at30fps. The cloak responds
and calms during the included recovery; exact drape-to-installed-idle continuity
still needs sprite/live review. No author approval, export or installation yet.
