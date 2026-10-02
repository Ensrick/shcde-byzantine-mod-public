# Hoplite death physics candidate R1

Author direction, 2026-10-02: only arrow death and forward melee fall; more natural
ragdolling; "Do ragdoll physics if you can". Candidate, pending visual review.

Edit contract: replace the two death collapses with Blender/Bullet jointed rigid
body simulations, baked onto the current Hoplite skeleton. Equipment may release
and settle separately. Protect original meshes, materials, rest lengths, scales,
finger local poses and every unrelated animation. No runtime or installed files
are changed. The backward clean slot is outside this review.

Model preservation checkpoint:
`../../buckle_metal_candidate/hoplite_buckle_metal.blend`,
SHA256 F17D6E84B4CA11E3836CD70D8B1ED469CD8E38CCB559BC8D7493B867CC3BE132.
The builder checks the exact source hash. Saved current fingers and original equipment.

Human-authored reference clips: Quaternius, Universal Animation Library 1,
CC0 `UAL1_Standard.glb`: Death01 for the backward hit/buckle; Fixing_Kneeling
for the start of the forward knee collapse. They provide coordination reference,
not a ready-made forward ragdoll. Current B3/B4 poses are preservation checkpoints,
not proof of animation quality. Existing Hospitaller code provides a local Bullet
authoring recipe, not a motion-quality benchmark.

Physics: gravity 9.81 m/s²; world and rig scales inspected in `probe.json`.
Connected bodies have locked translational joints and limited angular joints.
Local proxy limits are artistic bounds; no anatomical certification is claimed.
Simulation trajectory, baked scene, source fingerprints and audit are retained.
Review uses Cycles with atlas materials, lighting and team tint. Export/install
waits for author approval under `art/ART_PROCESS.md`.

## Implementation and checks

20 body proxies and 2 released equipment hulls per fall. The initial pose is
calibrated before Bullet starts: preserve object orientation when changing its
rotation mode; ignore overlapping collision-proxy pairs at handoff. Initially
separated limbs retain self-contact. Otherwise overlapping approximate torso
shapes create artificial impulses. Bone reconstruction error is 0.249 mm forward
and 0.442 mm arrow. Floor adjustment operates on evaluated original garments,
body and helmet; no cloth geometry or material is replaced.

Fresh reopen checks each fall at 449 quarter-frame samples and all 24 native
review phases. Twenty original meshes, 65 rest bones, 40 finger rotations and
all bone scales are unchanged. Minimum sampled body/prop clearance exceeds
1.5 mm. Joint flexion measurements are recorded, rather than certified by the
generic proxy limits: maximum knee bend is about 154 degrees; arrow elbow reaches
155 degrees. Anatomical wrist twist and triangle-level self-contact are not
certified. Body/equipment collision response is disabled to prevent the initial
strapped shield overlap from injecting energy; separate equipment drops have
their own floor collision and are inspected in the actual rendered clips.

The 24-phase review follows native 75 ms entries. Frames 0–45 use the first
20 phases, preserving the fall closely; the four settling poses use source
frames 51, 60, 70 and 82. The original 30 fps trajectory is also retained.
Blood-pool parameters and the current B2-size arrow are retained for later sprite
finishing. These clips show the motion without the finishing blood pool.

Reproduce headlessly with Blender 4.4, for `forward` and `back_arrow`:

```powershell
blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hoplite/actions/death_physics_r1/build.py -- forward
blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hoplite/actions/death_physics_r1/finalize.py -- forward
blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hoplite/actions/death_physics_r1/audit.py -- forward
$env:HOPLITE_HELMET='metal'
blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hoplite/actions/death_physics_r1/render.py -- --kind forward --native
python art/hoplite/actions/death_physics_r1/package.py
```

`out/` contains the physics scene, trajectory, baked scene and intermediate
renders. The tracked state JSON, build/audit records, scripts and small review
media preserve the recipe. Approval remains pending for both changed deaths.

## Handoff when this fork switched to Medium armor

Work stopped on author direction, 2026-10-02. Both actual Bullet simulations
and Cycles clips are saved in ignored `out/`; no sprite export or installation.
The last fresh audit has positive sampled body/equipment ground clearance and
unchanged mesh/rest/finger data, but fails the strict bone-scale check (unkeyed
retargeting residuals of approximately 3–5e-6). Restore original bone scales in
the builder before calling this a verified review candidate. Knee/elbow limits
also require visual assessment; sampled bends reach approximately 154/155°.
Do not treat these candidates as approved or complete. Next task is Armory
Medium armor; no further Hoplite changes in this fork unless requested.
