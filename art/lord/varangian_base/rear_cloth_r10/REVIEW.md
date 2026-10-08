# Lord cloak R10 — proposed third-attack review

Author: “Ok, keep trying, might have to redo the cloak.”

The accepted R6B attack body/head, proposed R7 outfit, original rig/fists,
equipment, colors and all non-cloak source meshes/materials/actions are protected.
No desktop/game/Steam, sprite export, deployment or approval in this work.

## Baseline and acceptance

R9 is retained, not overwritten. Its exact native cloth climbs/bunches and takes
large abrupt steps even with wind disabled. The zero-wind control has 18.739x
upper edge strain and a 184.5mm largest native step. That is the failed baseline;
wind contributes but is not necessary. Source/motion preservation alone is not
garment acceptance. See ../rear_cloth_r9/REVIEW.md.

Required: natural fitted neckline at the existing clasp; continuous smooth
shoulder/back cloth; no body penetration, rising/caught collar, abrupt jumps or
damaged-looking folds over complete attack/recovery; moderate headwind when
attacking; original body/weapon/equipment/materials unchanged. Review all five
angles and reopened intermediate samples, then obtain author approval. Numerical
clearance, a static render or a movie encode does not close U-LORD-03.

## Source and rejected preflights

Rebuild input: D:/CodexArtBackups/lord-varangian/cloth_repair_r9/conditioned_qhull_v2/Lord_Right_R9_NATIVE_SETUP.blend

SHA256: f43765c50d7031bdd22da6234920bd3b6d06215ffb7569dae416e4a196d02f78

Actual stored fixed rest and first key coordinates are identical. An earlier
inspection incorrectly assumed the key was named Basis; that script error and
its log remain preserved. The corrected inspection uses the actual first key.

The first regular-neckline cuts pinned the whole new upper rim. They fail:
new goals between the old attachment points enter the moving sleeve during the
strike. v2 records a double-winding sample in the left closed sleeve at176.
This is a failed feasibility check, not proof of the exact native solver force
causing the historical climb. Failed scripts/logs remain in regular_cut_v1/v2.
No simulation or promotion of those failed cuts.

## v3 actual rebuild

One continuous open-front U mantle connected directly to the rear cape:
1241 vertices,1152 quads,441 mantle vertices;49 columns by9 radial rows;
25 columns by33 rear rows including the shared seam. The neckline follows the
existing fitted collar points. One physical sheet, without the old two-panel
bridge/fan joins. The free front rim is allowed to move around the arms.

35 collar points retain existing proven anatomical attachment locations.
Old outer shoulder pins are absent. All fixed points AND fully fixed edges,
sampled at<=3mm, clear five closed supports at every one of181 action poses.
Minimum signed clearance13.329mm against a10mm threshold. This is a fixed-goal
check; it does not establish clearance of the free cloth or all visible armor.

The initial rest garment is fitted before simulation; no solver output is
projected, filtered, smoothed or synthesized. Cloth/self collision stay active;
all existing active collision bodies remain. Same physical coefficients, same
2.006kg nominal mass (mass per vertex adjusted for new vertex count), exact body
clock120..300 at60fps. First native run is zero-wind geometry control; it later
fails as recorded below. This rejected cut never becomes a working headwind
candidate. Native solver output is retained verbatim as independent replay.
Early cut reports can contain copied R9 fields; they are diagnostic prototypes,
not current result receipts. Use their own progress/raw evidence and rejection
record, never a copied prior candidate field, when investigating them.

Static front/rear120 pattern renders inspected: garment cut is intact and the
protected equipment/colors are visible. Other static pattern poses are NOT cloth
results: with physics disabled, only fixed goals move. Do not use them to claim
full-action garment fit.

Backup root: D:/CodexArtBackups/lord-varangian/cloth_repair_r10/

## Completed rejected rebuilds

The v3 full sheet completes300 native steps. Body/weapon error0, but its native
mantle strain reaches15.6795x, largest native step172.292mm,122 large-frame
reversals, and905 raw intersections at170. Mean relative hem rise109.0mm.
The frame150 exact native rear/front/quarter views show crumpled raised cloth.
REJECTED self-review. A feasible fixed seam and no initial self intersections
are insufficient. The initial surface audit finds0 nonadjacent crossings and0
non-neighbor pairs under4mm; zero wind is effective at all inspected clock
samples and the isolated effector collection contains only the zero-strength
steady field. Pressure/internal springs/shrink/dynamic rest are disabled.

Hybrid v1/v2 mantle prototypes are also rejected before simulation: skin transfer
does not keep the mantle clear of the sleeves/coif/clasp through the strike.
The corrected rig-local skin transform in v2 does not fix those intersections.
Do not simulate or promote them. No body joint or geometry was changed.

## Reference-based transfer — review candidate

The retained **accepted overhead** native cape recipe is the actual starting
benchmark, not our failed whole-mantle simulation. Its source is
codex_attachment_r12/overhead_60fpsC/recipe_snapshot/cloth_return_r10.py,
SHA25659cd7ead890f51307dfe17a3227b97ce072d56285bba13ad851f60dc3350d7a3.
An identical copy is checked in as reference_recipe_r12.py. It retains the
source's fitted/skinned shoulder mantle and simulates the hanging back sheet.
The mantle is NOT claimed to have cloth physics. The main cape has real native
Cloth and exact native replay. This construction/settings transfer changes
several coupled cloth factors; it is **not** an isolated cause experiment.

`transfer_reference_r12.py` applies it to the exact original R7 scene,
SHA256d4902b2a11b41b5bc1fcda473db90cfb8d1e6d2863effed2403f798967b59907.
1089 native vertices,33 rear-seam pins, flat material rest,45mm rear fitting,
quality12, mass/vertex0.05, bending0.05, damping3/0.2, tension/shear/compression15,
steady isolated headwind600/noise0/flow0. These are retained artistic simulation
settings, not a claim of physical costume mass or portable real-world wind units.
All source mantle/body/equipment/materials/actions are preserved.

`reference_r12_transfer_v1` completes all300 steps. All sampled raw crossings0.
Reopened361 half-frame samples pass actual displayed cape/body clearance,
including2mm thickness; protected meshes/materials/images/original actions/rest
rig are unchanged; body/weapon error0; raw replay error0.1265micrometers.
Maximum material-rest edge strain1.1955x; largest native step48.471mm;
large-frame reversals0. Full181-frame action rendered in all five fixed views.
Front/quarter170 visually inspected: main cape hangs intact behind the model,
unlike the full-sheet rebuild. This single-swing archive is historical diagnosis;
the selected repeat-loop candidate and review coverage are recorded below.

Single-action cape endpoints differ89.88mm, while hard attachments differ only
0.12micrometers. Three native warmup swings reduce this drift, but do not alone
make an exact loop. `transfer_reference_r12_air3.py` then changes only native air
damping1 to3 on that repeat recipe. Final review660..840 at60fps retains the
original0..90 body action at30fps. Native endpoint drift38.355mm; hard seam
drift0.12micrometers. All840 native steps retained. No native output filtering.

Selected native parent: `reference_r12_air3_cycles_v1/` under the backup root.
SHA256a964f4e807956a2dde6b7bc4d1820cb2f8d366ffca61754d3e8a50145852515a.
Actual reopened361 half-frame display samples pass listed body-surface crossings,
including2mm cloth thickness. Original meshes/UVs/weights, material graphs,
packed images, actions and rest rig are unchanged; body/weapon displacement0.
Native flat-rest edge stretch maximum1.19495x; maximum native step48.471mm;
large single-frame reversals0. These diagnostics are not universal anatomy or
cloth self-contact certification. All ten-frame native body-crossing checkpoints
are clear. Full181-frame five-view EEVEE diagnostics retained in `full_views/`;
EEVEE is agent diagnosis, not author shader approval.

## Explicit derived loop — current proposal

`close_attack_loop.py` retains the native scene/raw archive and writes a separate
3D display replay. During the last36 native frames/0.6second recovery, quintic
correction closes both position and discrete endpoint velocity of the free cape.
All pin samples and native frames1..804 are bit-identical to the parent. No body,
weapon, material or rendered-frame blending is used. Maximum correction39.366mm;
endpoint error0.12micrometers; velocity difference0.089micrometers/frame.

Selected scene:
`D:/CodexArtBackups/lord-varangian/cloth_repair_r10/reference_r12_air3_loop_v1/Lord_Right_Diagonal_R7_CUIRASS_PROBE_CLOTH_REVIEW.blend`

SHA256f6420041b06fcb0e221ae0dedd7a33a2b93a2f1666f62f3c52a324bc0a295670.
Display archive SHA25651bfd2e48cdf9e28b2af5192af55b0eeef2e8f5933ca8ec2946e69f964a8ca9f.
Final actual saved/reopened361 half-frame audit also passes listed display/body
crossings and original asset/action/body preservation; replay error0.181micrometers.
Derived loop rest-edge stretch maximum1.22194x, native-step maximum48.471mm,
large single-frame reversals0. Closing the recovery slightly increases strain;
it does not create a new large-step reversal by this diagnostic definition.
The shoulder mantle is the fitted/skinned original, **not Cloth**. The hanging
cape originates in real native Cloth; this final loop is **not untouched solver
output**. Other Lord actions are unchanged and not newly certified.

Author review renders use the actual Cycles atlas material/light/team-tint path
at two fixed cameras, all181 frames. First8-sample un-denoised preview is retained;
the clearer version uses16 samples and OpenImageDenoise solely for rendering.
This does not alter candidate geometry/motion/materials/lights. Orthographic
game rear camera uses configured30-degree elevation; the second is a closer
front-quarter view. Resolution240x320 per view, twoCPU threads per job. The only
modified interval804..840 has additional five-view EEVEE diagnostic coverage.
All185 recovery diagnostic frames opened on10 tiled pages. At this preview
scale, no rising/caught collar, collapsed hem, body penetration or abrupt cape
shape change was observed. This is still-image sequence inspection, not a claim
of realtime playback or independent review. The full-action Cycles page coverage
is listed separately in the final manifest.

No author acceptance, source promotion, sprites, export, runtime or installation.
U-LORD-02/03 remain open. This is a **single-agent self-review**, not independent
review or realtime playback verification. Final compact hashes, coverage and
transport checks are recorded in `PROPOSED_CLOAK_REVIEW.json`.

Reproduce headlessly from the repo root, with a **fresh** output directory:

```powershell
& art/lord/animation_review/run_review.ps1 `
  -Scene 'D:/CodexArtBackups/lord-varangian/right_diagonal_r7/armhole_probe/Lord_Right_Diagonal_R7_CUIRASS_PROBE.blend' `
  -Script 'C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/rear_cloth_r10/transfer_reference_r12_air3.py' `
  -Mode 'D:/CodexArtBackups/lord-varangian/cloth_repair_r10/FRESH_REVIEW_DIRECTORY' `
  -Tag 'lord_r10_FRESH_REVIEW_TAG'
```

Reopen the native result with `../audit_return_cloth_r10.py` and measure it with
`measure_reference_native.py`/`inspect_loop_endpoint.py`. `close_attack_loop.py`
refuses an uncleared native parent. Run that on the native scene into a second
fresh directory, then rerun the saved-scene audit on the derived candidate.
Do not change the source/body action to hide a failed garment.

Render the derived scene with `render_cycles_clean.py`, passing `game_rear OUT`
and `quarter OUT` to separate output directories named `cycles_game_rear` and
`cycles_quarter`. Keep a copy of the original derived report beside those dirs.
Then `package_cycles_action.py REVIEW_ROOT FRESH_MONTAGE_DIR`, followed by
headless `encode_action.py MONTAGE_DIR/overview FRESH_VIDEO.mp4` and
`verify_action_transport.py FRESH_VIDEO.mp4 FRESH_DECODE_DIR`. Finish with Python
`check_transport_pixels.py FRESH_DECODE_DIR`. `prepare_contact_pages.py` tiles
all181 original frames without editing assets for visual inspection. Decoder
and encoder explicitly bind the temporary Blender context scene: otherwise the
operator can decode the original candidate's current frame repeatedly. A wrong
first-frame decode was retained and the same unchanged MP4 passed after that
context correction; the pixel threshold was not relaxed.

Transport checks cannot establish animation quality. Exact setup/raw/candidate,
effective recipe/report and derived display archive are reproducibility evidence.
The local `.gitattributes` preserves exact Python bytes across Windows checkouts;
otherwise automatic LF/CRLF conversion would invalidate frozen recipe SHA pins.
Do not describe a successful transfer of several coupled settings as proof of
the failed R9 garment's exact initiating cause.
