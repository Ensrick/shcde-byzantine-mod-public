# R153 gravity sling prototype

**PROTOTYPE, not installable. Strict contact checks FAIL. Author source review is
pending. No sprite export, active-bank replacement, runtime change or game write.**

The author accepts the shown forward/rear shooting appearance but rejects the
high floating spear and rigid-looking sling. Their exact correction and protected
scope are in REQUEST.md. R147 actor sources remain unchanged, including fists,
bow/shield, horse, original cape, texture/team assignments and shooting timing.

The full rigid2.76m spear is carried about27cm lower along its shaft. Its lower
end remains beside the horse's anatomical RIGHT flank; horse forward is-Y and
right is-X. A bounded damped/contact-aware guide keeps it rigid. It is **not a
free coupled physical spear**: exact four-surface contact projection and measured
support targets guide it. This limitation matters; a later complete-gear audit
finds contacts that those four fitting surfaces missed.

The new25mm leather band uses actual native Blender Cloth. Gravity is9.81m/s²,
wind/turbulence off. Hidden copies of the evaluated outfit, original cape, arms
and horse supply enabled Collision surfaces. Only the new gear/proxies change.
The cuff ends are pinned; the torso-bearing section has.50 goals and a small
shoulder bearing has full goals, pin stiffness5. Free spans have no intermediate
goals. This is guided leather, not a freely slipping loop. Two complete action
cycles warm the simulation, then the third is captured without temporal filtering
or rest blending. Original actor clocks are never rewritten. Raw captures are
in `_work/native_D_*.npz`; the final new props are frozen on the original source
clock for native reopening. Freezing a loop endpoint does not prove physical
seam continuity: native last-to-first gaps remain53,94 and141mm.

The maximum clockwise torso turn is `standing_aim_3`, measured from the captured
chest clasp with unwrapped yaw about-194° at full draw. This is the rear-right
relative aim, not simply a right-side camera. `aim_inventory.json` records all
eight original clips; aiming and camera facing are distinct.

## Actual checks and visual evidence

Three separate scenes cover forward0, maximum right3 and rear4. Each has a full
four-second native Cycles clip with three fixed cameras, whole horse/lance visible,
and four-phase torso close views. Native pixels use the sprite renderer's current
lighting preset; composition adds gray backing and labels only. All nine decoded
40-frame view sheets and all three close sheets were opened for self-review.

Each candidate was independently reopened against its original source:209 mesh
and host records,80 original materials/texture bindings,35 original action records
and9 evaluated actor poses are preserved. The report field `original_action_curves`
currently counts all saved action records including new proxy leftovers, so use
the original fingerprint dictionary for the actual protected35 count.

The251 whole/half/targeted-quarter samples per scene found pole intersections in
0 forward,5 maximum-right and26 rear samples, chiefly missed shield/equipment
surfaces. Sling contacts remain in all three scenes (cape, outfit and some tack).
These are failures, not excused as intended touching. The pole stays rigid to
about1µm. Contact-free four-proxy integer fitting was insufficient for a complete
equipped/interpolated check. Large measured direction changes near the original
source-clock wrap also need investigation; rendered frames alone do not certify
the unsampled loop interval. Read the exact audits and SELF_REVIEW.json.

Do not repeat arbitrary offset/goal trials as proof of realism. The body route
was seeded from `sling_fitting.centerline`, which is pre-projection metadata,
**not** the actual evaluated coherent R152C ribbon centerline. That is a concrete
next diagnostic: use actual evaluated band/cape geometry, inventory pin contacts,
include full visible gear in fitting, then rebake a separate candidate. No shaft
warping, actor/finger deformation or softened acceptance tests to conceal it.

## Reproduce / continue

Use hidden headless Blender through `../rested_carry_r149/run_local.ps1`, two
threads, fresh tags, and wait for actual process exit before dependent work.
Set `R153_AIM` to `standing_aim_0`, `_3` or `_4` in each command environment.

1. `inspect_source.py` audits the eight captured torso turns.
2. `build_supported.py` creates C source/cache proposals from protected R147.
3. `bake_periodic.py` reads its exact C cache and writes D native guided drape.
4. `audit_bounded.py` independently reopens D and runs251 contact samples (500s
   runner budget); zero exit means audit completed, never that clearance passed.
5. `render_package.py` makes native close/full frames for that action.
6. After all jobs exit, run `compose_review.py` with bundled Python, open every
   decoded sheet and close view, then `finish.py` binds media/audits and hashes
   backups in `C:/CodexArtBackups/border-rider/gravity_sling_r153`.

All earlier failed trials and their logs remain evidence. A/B/C are rejected
experimental drapes. D is a review prototype only. `FAILED_REVIEW.json` explains
their failures and the audit-timeout correction. No original scene is overwritten.

Blender's documented [pinning](https://docs.blender.org/manual/id/4.4/physics/cloth/settings/shape.html)
and [object collisions](https://docs.blender.org/manual/id/4.1/physics/cloth/settings/collisions.html)
describe solver controls; the settings above are local experimental choices, not
a published proven rifle-sling setup or proof of historical lance carrying.
