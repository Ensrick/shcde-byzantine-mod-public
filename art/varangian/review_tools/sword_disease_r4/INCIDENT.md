# Shield-driven body flailing: source correction R4

The author rejected R3: "The shield flung the body around." Its original scene,
movies, helpers and receipts remain unchanged; `rejected_r3_inventory.json`
records their hashes. No game installation was involved in this correction.

R3 already estimated an 80 kg body, 14.5 kg worn equipment, 5 kg shield and
1.3 kg sword. Its coupled shield contact/strap joint could brace and lever the
body. That is the working explanation for the observed secondary roll; the
mass numbers alone did not establish natural motion. The raw head trajectory
rebounded by over 0.30 m after the first fall.

R4 solves the body and sword first. The shield's estimated load is distributed
over the left arm, but the body world contains no shield rigid body or strap
joint. The board cannot send forces back into the torso. Increased impact
damping is an artist parameter. A native-length arm guide gives the board room
to settle, and a geometric follower preserves its attachment with bounded
loosening: 75 degrees per local axis and less than 9 cm of slide toward the
wrist, starting after the protected guard entry. This is a controlled art
approximation; the strap is not a calibrated material simulation.

| Requirement | Evidence and acceptance boundary |
|---|---|
| Heavy body falls once without being flung by shield | `onset_checks.json` reproduces R3 rebound RED and checks R4; reopened native world must contain only the body segments and sword as active bodies. Whole action still requires visual review. |
| Arm and shield settle plausibly | Native-length arm reach, gradual forearm turn and later settling; full actual board/armor/head/leg/floor checks. Trial M passed contact checks but left the board hovering, so it was retained and superseded. |
| Original appearance, anatomy and guard remain | Original R7 source hash; 65 rest bones, 40 finger bases, native lengths, guard equipment mounts through frame 1 and clasps throughout. Full mesh/material/texture preservation checked after cloth. |
| Cloak follows the corrected fall | Fresh native cloth with sewn-neck pins and actual body/prop collision meshes; complete multi-angle render review. |
| Complete reviewable proposal | All 163 frames at 30 fps, three fixed views, final hold, 21 readable frame banks and three MP4s. Author verdict remains pending. |

Trials A-L are preserved under the generated review directory. B was stopped
to replace unnecessary eager million-triangle BVH construction with conservative
world-bound rejection and lazy BVHs; no contact requirement was removed.
Later failures identified the board crossing actual armor on the upper arm,
forearm and shoulder. The arm's elbow plane, reach, strap clearance and final
support height were corrected. The current proposal must pass the same actual
surface gates, not only its mass or attachment checks.

Limits: sampled triangle intersections do not prove containment or continuous
collision safety. Cloth is reviewed separately. Segment masses and selected COM
fractions use published anthropometry with explicit rig mapping and equipment
estimates; proxy inertia is not a calibrated human tensor. The guide and follower
do not conserve the energy of one complete body/shield system. Review is by the
same agent, not an independent review, and is not author acceptance or game QA.
