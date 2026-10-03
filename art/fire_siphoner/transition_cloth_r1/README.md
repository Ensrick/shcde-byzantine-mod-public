# Fire Siphoner transitions and helmet plume

**2026-10-02 follow-up:** the author correctly reported that the R2 plume barely
moved. Keep this R2 result as an immutable motion/model checkpoint. The revised
physics and matched rendered comparison are in
[`../plume_motion_r3/README.md`](../plume_motion_r3/README.md). That candidate
preserves the R2 motion master and retunes only plume physics/display fitting.
Author appearance review is pending; neither version is a sprite/game install.

2026-10-02. Author: "Ok finish the transition polish and add cloth physics to
the helmet plume." Proceed from the reviewed alert and approved downward
rest/inspection. Preserve the existing performances and model in new candidates.

Immutable main source: `../idle_candidate/inspection_r1/fire_siphoner_weapon_inspection_r1.blend`,
SHA256 `d58ef56f4eb9e9987cbab7a957690706a298e1986794433a1ae28a5ac0353732`.
No source scene, shared helper, original action, weapon socket, finger pose,
material or unrelated unit may be changed. Allowed: separate bounded transition
actions, synchronized death playback trimming, and native cloth simulation for
the existing helmet plume with its attachment and team material preserved.

Use existing coordinated full-body performances, not new isolated-joint motion.
Keep hand/weapon contact during interpolated frames; inspect complete motion,
head/plume contacts and world-space foot behavior. Endpoint interpolation alone
does not establish a safe transition. Death body/prop/arrow/blood must share one
time mapping and preserve the final corpse. No digging or ladder clips.

Plume motion should be small and damped, with wind/noise disabled. Identify its
actual root surface before simulation. Enable and record real colliders during
the bake; a configured but disabled collider is not collision coverage. Store
native samples separately from any loop-seam treatment, preserving physics
provenance. Saved candidates must play without construction callbacks.

Headless Blender only. 3D review before any sprites or install; no game launch.
This request authorizes art polish, not runtime deployment. Results and actual
check coverage will be recorded here; appearance review remains separate.

## Motion result

`motion_receipt.json` records 18 separate joins, in forward/reverse pairs:
rest/ready, rest/hip-fire, ready/hip-fire, rest/walking, walking/running,
rest/running, ready/vertical bash, ready/diagonal bash, and rest/cheer.
The original 353 actions, 51 meshes, 75 materials, 40 packed images and
65 bind-bone matrices were fingerprinted and preserved. Neither original
melee performance nor the approved static hip-fire endpoint is rewritten.

The current shortened front grip exposed a real old-walk dependency: with the
correct current hand-local mount, the old left palm missed the new front grip by
270mm. `FS_Current_Grip_Carry_Walk_Polish_R1` keeps every non-arm gait channel,
and refits only both complete arm chains and a paired prop track. Original
finger rotations, glove skin, prop geometry, sockets and all original walk
actions stay intact. Walking review cadence stays 32 phases / 1.2 seconds;
reserve running stays 32 phases / 0.8 seconds. Runtime speed was not changed.

The bridges use coordinated source poses, quintic timing and target-based
two-bone arm/leg fitting. Large stance changes take two short steps with a
small lateral weight shift. Where needed, the pelvis lowers just enough for
leg reach (under 30mm), rather than stretching the leg or moving the foot.
The weapon can rotate around its rear grip; palm orientation is interpolated
relative to the weapon or forearm. Any temporary palm cant smoothly returns
to zero at the exact endpoints. Reverse joins reverse the complete safe motion.

Wrist diagnostics are clip-specific fitting contracts, **not anatomical proof**:
8 degrees for the downward walking refit; 10.5 for reviewed ready/rest joins;
the accepted R24 firing endpoint already uses its original 20-degree cap
(19.95 right / 17.42 left). That existing contract applies to joins involving
R24. The initial probes mistakenly imposed the rest/ready cap on R24 and were
rejected; the rejected reports are retained. No cap exceeds the source R24
contract. Forearm twist remains within +/-65 degrees, elbow flexion 15–145.

Integer-frame device/body and unmasked underlying forearm intersection checks
pass for the selected joins. Half-frame fresh-file checks are separate in
`fresh_checks.json`; completion and author-review fields are authoritative.
The source footsteps and body/prop endpoints are exact. The new bridges join
canonical phase-one clip endpoints; arbitrary runtime gait interruptions still
require phase mapping in the exporter/runtime. These are new AI-planned targets
between human-library-derived performances, not human-authored transition clips.

## Plume recipe and reproduction

R2 sampling correction: the full half-frame audit found a maximum 1.151mm palm
gap only in walk/run joins. The 1mm check was retained. `refine_fast_join.py`
rebuilds those two joins with 97 IK samples at 160fps over the same 0.6 seconds;
it preserves every parent action and the original gait/model. R1 remains a
checkpoint. `simulate_plume_bank.py --refresh` verifies the preserved parent's
hash and unchanged clip specifications before reusing their caches, and
re-simulates the two changed actions. Full textures are restored from the new
motion master, and the fresh geometry checks are repeated.

The original plume is 36 separate 63-vertex strands. The highest point is the
crest of their curve, **not** their helmet attachment. Use each strand's front
terminal section (minimum local Y), a full root pin within 25mm geodesic distance,
and a taper to 45mm. Direct Cloth on these thin closed strands produced rejected
jitter. The final recipe in `plume_proxy_common.py` instead simulates an 11x5
quad ribbon through the mean strand profile. Pin its first two rows, taper the
next rows to 0.9/0.85, and support the remainder with a 0.8 rest-shape goal.
Quality 20 and strong air damping make its motion small. This is explicitly
goal-supported horsehair Cloth, not a free flat flag. The detailed original
2268-vertex mesh follows native proxy positions and local patch orientations
with its original rest offsets. The frame-one mapping must reproduce the
original geometry within one micrometre. No detailed strand is remodeled.

The original render mesh has 70x scale; simulate the proxy at metre scale,
then map samples back to unchanged mesh coordinates. Preserve material, UVs,
team-color settings, original base vertices and parent fitting.

The two plume helpers use real Blender 4.4 Cloth, gravity, damping, and enabled
helmet/head/torso/sleeve/ground colliders. Wind, turbulence and other fields are
zero. Self-collision is disabled on the ribbon. Only the embedded root region
is excluded from object collision. Collider names
and hidden underlayers actually excluded are recorded for each clip. A first
free-strand prototype deformed excessively; its metrics remain as rejected
evidence, not a result.

Run headlessly from the repo with `../run_blender.ps1` in this order:

1. Immutable inspection scene + `build_polish.py` -> motion master/receipt.
   For the final R2 result, run that master + `refine_fast_join.py` before the
   final physics bake. To reuse a verified R1 physics bank, run the R2 master
   + `simulate_plume_bank.py --refresh` instead of rebuilding all clips.
2. Motion master + `simulate_plume_bank.py` -> `native/*.npz` and cloth receipt.
   The physics worker strips render-only assets in memory to reduce load; it
   **never saves that stripped scene as the art master**.
   Then run `align_cloth_joins.py` in ordinary Python: it preserves the untouched
   banks under `native_unaligned/` and matches display boundaries to the
   canonical cached shape of each source/target pose. Native arrays are not edited.
3. Motion master + `build_plume_bank.py` -> full textured cloth master/receipt.
4. Cloth master + `audit_final.py` -> fresh-file check report.
5. Cloth master + `render_final.py`, then again with `--proof` and `--joins`;
   outside Blender run `assemble_final.py` with the bundled Python/Pillow runtime.
   Inspect the real-frame sheets, then run `audit_media.py --record-agent-review`.
   Never use that flag as a substitute for actually looking at the sheets.

Untouched 55-vertex native proxy samples, deterministically mapped detailed
strand samples, and display samples are saved separately. Loops use a
measured short seam correction, with raw physics retained; full roots are frozen
to their attachment after measuring native drift. Nothing adds sine-wave wiggle,
wind or noise. The full model stores absolute shape samples with one separate
plume action per clip. Play **body + prop + plume** together at the listed
cadence. The saved scene plays without construction callbacks, live simulation
or an external cache. Physics settings remain reproducible from the script.
Because individual physics clips begin from different settled poses, transitions
also match canonical plume endpoints over a bounded 0.35-second quintic window.
The largest correction is measured in the cloth receipt; this is explicit
display fitting, not a claim that raw independently baked clips already join.
The full native proxy/mapped output and pre-alignment caches remain separate.

The default saved preview is relaxed rest at its correct 16fps. The saved scene
contains `FS_Polish_Select_Clip_R1.py`: change `clip` and run that optional text to
select the three tracks and their cadence together. It is a convenience selector,
not a playback callback. In Blender 4.4, absolute key frames are readonly and
automatically spaced. Repeated floating-point increments accumulate a measurable
timing error on long banks: key 441 was at 4409.989746, not 4410. Build all shapes
before assigning actions, record each actual `ShapeKey.frame`, and use those
real times in a dense evaluation-time curve. Do not assume `index * 10` is exact
or that setting evaluation time changes the new key's readonly position.
`key_api_probe.py` is only a small API probe; the full-bank check discovered the
accumulation. The fresh audit checks real saved geometry against the cached arrays
at start/middle/end of every bank.

Rotation checks normalize quaternion values and compare the shortest equivalent
arc. A raw signed rotation difference produced a false 359.94-degree “snap” on
the walk; the actual change was 0.056 degrees. The original single actions also
return to the same spatial pose with tiny quaternion-length drift, so raw
component equality is not a valid pose test. Neither correction changes those
source clips. The cache fitter verifies their opening/closing poses before
matching their plume recovery endpoints.

These living-action candidates do not replace the approved R2 death scenes.
Their accepted body/drop/blood/arrow performance and terminal corpse are preserved
in `../death_candidate/r2/`; death plume baking and synchronized game pause trimming
remain an explicit separate integration item. No export or install is implied.

The physical method uses the native
[Blender Cloth workflow](https://docs.blender.org/manual/en/4.1/physics/cloth/examples.html).
Specific settings and all claimed local check results come from our saved receipts.

## Current checks — R2

`fire_siphoner_polished_cloth_r2.blend` is the latest full textured master.
`final_receipt.json` identifies its hash and every three-track action pair.
`fresh_checks.json` completed successfully from that saved file: 19 new motion
clips/joins sampled every half frame, maximum palm gap 0.417214mm, maximum
half-frame arm rotation 2.171410 degrees, and zero tested device/body/unmasked
forearm intersections. All 27 saved plume banks match their source display
arrays at start/middle/end within 0.000031mm. Original 51 meshes, 353 actions,
75 materials, 40 packed images and 65 bind matrices match their fingerprints.
The parent R1 actions remain available as checkpoints. No original performance
or base mesh was overwritten.

These are actual numerical results, not visual approval or certification of all
garment self-contact. Final rendered samples were inspected from multiple angles;
the author's review of the timed previews remains pending. No sprites,
sound changes, runtime state routing, game launch or install occurred here.

## Review previews

`render_final.py` renders the actual R2 model, body, prop and baked plume together.
`assemble_final.py` only arranges those rendered frames; it does not generate or
retouch art. Living-motion previews sample every second scene frame and use the
receipt's real clip cadence. The plume close-up uses every second frame of the
20fps inspection clip. These compact previews are not the resolution of the
underlying action tracks or a substitute for the subframe checks.
Duplicate loop endpoints are omitted; GIF centisecond rounding uses cumulative
time, preserving the 1.2-second walk and 0.8-second reserve run.

- `rest_ready_cycle.gif`: relaxed rest to alert and back, side and three-quarter.
- `hipfire_cycle.gif`: low carry to the approved hip-fire pose and back.
- `walk.gif`, `run.gif`: preserved gaits with current-grip fits and baked plume.
- `plume_detail.gif`: side close-up of the physically simulated detailed strands.
- `*_motion.png`: six samples of each preview for whole-path inspection.
- `*_join_proof.png`: side and three-quarter start/middle/end proofs for all
  nine forward join paths; the reverse joins use the same reversed body paths.
- `rest_to_aim_four_angles.png`, `walk_four_angles.png`, `run_four_angles.png`:
  front, side, back and three-quarter proofs at start, midpoint and end.

`review_receipt.json` records the final media completeness, hashes and local
visual review separately from the author's pending approval. Render-only lighting
and red-team display settings are never saved over the preserved art materials.
