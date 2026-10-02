# Hoplite forward melee death R3

Author, 2026-10-02: "That's maybe a bit too rigid, but it works for the ranged
death. Let's do the melee death over".

The R2 arrow death is approved as seen, and is immutable in this round. Revise
only the forward melee death: allow controlled torso flex and shoulder give
during the collapse and impact, with a flat prone landing and no limbs folding
underneath. Preserve the original outfit, materials, rest bones, scales and
finger poses. No sprite export, runtime edits or installation.

Immutable source: `buckle_metal_candidate/hoplite_buckle_metal.blend`, SHA256
F17D6E84B4CA11E3836CD70D8B1ED469CD8E38CCB559BC8D7493B867CC3BE132.
R2 forward is a rejected stiffness checkpoint. The original onset reference
remains Quaternius Universal Animation Library 1 (CC0), Fixing_Kneeling, with
provenance inherited from R1. Reference poses and limited proxy checks do not
certify natural motion; evaluate the new Cycles multi-angle clip independently.

Physics and baked scenes are retained in ignored `out/`. Saved geometry,
materials, fingers, scale/rest data, sampled floor contact, torso flex/flatness
and elbow/wrist/knee/ankle placement are checked before review. Landmark sampling
is not continuous triangle collision proof.

The revised onset deepens the reference-led knee/hip buckle and places the arms
slightly forward as the gear releases. Bullet's spine/clavicle joints have small
angular ranges instead of fixed connections; hips and neck have more give.
Knee folding stays restrained, and broad torso colliders retain prone contact.
The knee hinge sign is corrected: the old sign amplified the existing bend,
producing about 131 degrees and leaving the shins propped up; the corrected
saved motion peaks at about 66.49 degrees. The shield drops to the side as before.
The saved motion reaches about 34.04 degrees pelvis-to-chest flex during the fall.
A bounded art correction of the bake gradually relaxes 70% of the remaining
spine curl over source frames 32–52, preserving physical limb orientations.
This cleanup is explicitly separate from the Bullet simulation, which is retained
in `out/forward/trajectory.json`. Final waist flex is about 3.46 degrees; final
chest facing is about 5.17 degrees from horizontal. These are local proxy/rig
measurements, not anatomical certification or an author verdict.

Fresh-reopen checks: 449 quarter-frame samples, all 24 native output poses,
331 contact-window and 269 settled landmark samples; no elbow, wrist, knee or
ankle beneath the torso in those windows. Original 20 mesh geometries/material
assignments, 65 rest bones, 40 finger rotations, saved scales and 20 material
node/texture fingerprints are protected. Minimum body floor clearance is about
1.53 mm in the sampled saved motion and 1.74 mm across the native poses. In the
settled window, neither ankle rises more than 83.62 mm above its knee. Review
the Cycles pictures too; numeric checks do not certify animation quality.

Reproduce with Blender 4.4 headlessly: `build.py -- forward`,
`finalize.py -- forward`, `audit.py -- forward`, then `material_audit.py`.
Set `HOPLITE_HELMET=metal`; render `--kind forward --native`, `--still`,
`--still --before`, `--still --diagnostic`. Package with the bundled Python
runtime (`package.py`, `record_review.py`). Native 24-phase review uses 75 ms
per phase with a one-second corpse hold; reference carrier sequences are recorded
in `art/hoplite/CARRIER_KNIGHT.md` (Death B, 24 phases) and
`art/hoplite/CARRIER_PIKEMAN.md` (forward death 113), both delay 2, three 40 Hz ticks.
