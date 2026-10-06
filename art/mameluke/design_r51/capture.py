"""R51 step 2: capture the 32 gallop phases of the Mameluke barding and its colliders.

Adapts shcde-byzantine-mod art/cataphract/review/canter_current_r53/capture.py (+ its driver's
walk_current_r49/barding.py trunk-only skin) to the Mameluke riding scene built by mameluke_scene.py
(the copied render_back_carry.py setup). Phase i is t = i*0.8/32 of riding_shot_r80.lower(s, t, 0), the Border Rider
gallop (32 native phases, 0.8 s, 40 Hz). The rider's upper body is held at the forward shot's t=0 pose for every
phase so the collider set loops exactly with the gallop (see README deviations).

Writes only to D:/CodexArt/shcde-mameluke-design/design_r51 and capture_receipt.json next to this file.
Run from the shcde-byzantine-mod root with the Border Rider reference scene open:
    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script <this> -Tag claude_mameluke_r51_capture -TimeoutSec 3600
"""
import sys, json
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy
import numpy as np
import mameluke_scene as ms

W = Path('D:/CodexArt/shcde-mameluke-design/design_r51'); W.mkdir(parents=True, exist_ok=True)
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []))
VARIANT = ARGS.get('variant', 'lance')
UPPER_T = float(ARGS.get('upper_t', '0'))
PERIOD, SECONDS = 32, .8
ARMOR = ['Cataphract_R6_Front_Quarter_Armor', 'Cataphract_R7_Hind_Quarter_Armor']
TRUNK = {'Body', 'Torso', 'Torso2', 'Torso3', 'Back'}           # walk_current_r49/barding.py, unchanged

m = ms.build(VARIANT)
by, horse, scene = m['by_name'], m['horse'], bpy.context.scene
horse_body = bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
assert any(x.type == 'ARMATURE' and x.object == horse for x in horse_body.modifiers), 'horse body not driven by AnimalArmature'


def evaluated(ob):
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg)
    me = e.to_mesh(preserve_all_data_layers=True, depsgraph=dg)
    q = np.array([list(e.matrix_world @ v.co) for v in me.vertices]); faces = [tuple(p.vertices) for p in me.polygons]
    e.to_mesh_clear(); return q, faces


liner = by['Byzantine_Mail_Front_Slit_Liner']
liner_faces = len(evaluated(liner)[1])
COLLIDERS = {
    'Horse': [horse_body],
    # Cataphract R53 'Rider' = torso + bracers/greaves/boots + gloved hands. Mameluke equivalent: his lamellar
    # (torso, skirt and thighs), mail liner when it has a surface, the same Varangian greaves/boots and gloved hands.
    'Rider': [by['Mameluke_Dark_Metal_Lamellar_R8']] + ([liner] if liner_faces else []) +
             [by['Cataphract_Varangian_Bracers_Greaves_Boots_R2'], by['Cataphract_Varangian_Gloved_Hands_R2']],
    'Saddle': [by['Cataphract_R6_Curved_Saddle_Seat'], by['Cataphract_R6_Curved_Pommel'], by['Cataphract_R6_Curved_Cantle']]}
armor = {n: by[n] for n in ARMOR}


def install_trunk_skin():
    """walk_current_r49/barding.py install(), applied at the current (stationary reference) pose."""
    result = []
    for name, ob in armor.items():
        modifiers = [x for x in ob.modifiers if x.type == 'ARMATURE' and x.object == horse]
        assert len(modifiers) == 1 and not modifiers[0].vertex_group, (name, [(x.type, x.name) for x in ob.modifiers])
        assert not modifiers[0].use_deform_preserve_volume
        original = np.array([list(v.co) for v in ob.data.vertices])
        weights = [{ob.vertex_groups[g.group].name: g.weight for g in v.groups} for v in ob.data.vertices]
        transforms = {b.name: ob.matrix_world.inverted() @ horse.matrix_world @ horse.pose.bones[b.name].matrix @ b.matrix_local.inverted() @ horse.matrix_world.inverted() @ ob.matrix_world for b in horse.data.bones}
        changed = 0; fit_error = 0.; fallback = 0
        for i, all_weights in enumerate(weights):
            row = {n: w for n, w in all_weights.items() if n in horse.data.bones}
            total = sum(row.values())
            if total < 1e-6: continue
            row = {n: w / total for n, w in row.items()}
            keep = {n: w for n, w in row.items() if n in TRUNK}; s_ = sum(keep.values())
            if s_ > 1e-5: keep = {n: w / s_ for n, w in keep.items()}
            else: keep = {'Back' if 'Hind' in name else 'Torso3': 1.}; fallback += 1
            if sum(w for n, w in row.items() if n not in TRUNK) < 1e-6: continue
            old = sum((np.array(transforms[n]) * w for n, w in row.items()), np.zeros((4, 4)))
            new = sum((np.array(transforms[n]) * w for n, w in keep.items()), np.zeros((4, 4)))
            target = old @ np.r_[original[i], 1.]
            co = np.linalg.solve(new, target)
            fit_error = max(fit_error, float(np.abs(new @ co - target).max()))
            ob.data.vertices[i].co = co[:3]
            for n in row: ob.vertex_groups[n].remove([i])
            for n, w in keep.items():
                (ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)).add([i], w, 'REPLACE')
            changed += 1
        assert fit_error < 1e-6
        ob.data.update(); result.append({'name': name, 'changed_vertices': changed, 'fallback_vertices': fallback, 'protected_rest_fit_error': fit_error})
    bpy.context.view_layer.update()
    return result


# (a) "Before": R50's barding exactly as render_back_carry.py evaluates it in the gallop (capture-style evaluation,
# SUBSURF/SOLIDIFY off), for the opening measurement only. Not a physics input.
r50_sub = [(x, x.show_viewport) for ob in armor.values() for x in ob.modifiers if x.type in ('SUBSURF', 'SOLIDIFY')]
for x, _ in r50_sub: x.show_viewport = False
before_samples = {n: [] for n in ARMOR}
for phase in range(PERIOD):
    m['pose'](phase * SECONDS / PERIOD, 'riding', upper_t=UPPER_T)
    for n, ob in armor.items(): before_samples[n].append(evaluated(ob)[0])
for x, v in r50_sub: x.show_viewport = v

# (b) Scene binding. R6/R7's 'Evaluated_upper_surface_fit' SHRINKWRAP targets 'Kenchoo_Barding_Collider', which R50
# does not append: it arrives as a hidden dependency still deformed by the Mameluke file's own 'AnimalArmature.001',
# so it never gallops (scene_probe.json). In the Cataphract scene this collider follows the horse being captured.
# Re-point it exactly as R50's retarget() re-points appended objects: armature -> AnimalArmature, parent -> Horse_Turntable.
collider_dep = next(x.target for x in armor[ARMOR[0]].modifiers if x.type == 'SHRINKWRAP')
assert all(x.target == collider_dep for ob in armor.values() for x in ob.modifiers if x.type == 'SHRINKWRAP')
binding = {'object': collider_dep.name, 'in_scene': collider_dep.name in scene.objects,
           'old_parent': collider_dep.parent.name if collider_dep.parent else None,
           'old_armature': [x.object.name for x in collider_dep.modifiers if x.type == 'ARMATURE']}
for x in collider_dep.modifiers:
    if x.type == 'ARMATURE': x.object = horse
if collider_dep.parent is not None and collider_dep.parent.name.startswith('Horse_Turntable'):
    mw = collider_dep.matrix_world.copy(); collider_dep.parent = bpy.data.objects['Horse_Turntable']
    assert np.allclose(np.array(mw), np.array(collider_dep.matrix_world), atol=1e-6)
binding.update({'new_parent': collider_dep.parent.name if collider_dep.parent else None,
                'new_armature': [x.object.name for x in collider_dep.modifiers if x.type == 'ARMATURE']})
m['pose'](8 * SECONDS / PERIOD, 'riding', upper_t=UPPER_T)
binding['phase8_max_distance_to_scene_horse_body_mm'] = float(
    np.linalg.norm(evaluated(collider_dep)[0] - evaluated(horse_body)[0], axis=1).max() * 1000)
print('## barding collider binding', binding, flush=True)

# (c) Back to the stationary reference pose (R50 place_on_back): record its armour surface, then install the skin.
m['pose'](0., 'stationary', upper_t=0.)


def stage(ob, keep):
    saved = [(x, x.show_viewport) for x in ob.modifiers]
    for x in ob.modifiers: x.show_viewport = x.type in keep
    q = evaluated(ob)[0]
    for x, v in saved: x.show_viewport = v
    return q


SKIN_STAGE, CAPTURE_STAGE = ('MASK', 'ARMATURE'), ('MASK', 'ARMATURE', 'SHRINKWRAP')
ref_before = {n: (stage(ob, SKIN_STAGE), stage(ob, CAPTURE_STAGE)) for n, ob in armor.items()}
skin = install_trunk_skin()
ref_after = {n: (stage(ob, SKIN_STAGE), stage(ob, CAPTURE_STAGE)) for n, ob in armor.items()}
# barding.py's guarantee is the skinned (armature) surface at the install pose. The later NEAREST_SURFACEPOINT
# shrinkwrap can flip a vertex to another nearest surface on ~1e-6 m input differences (reproduced with the
# Cataphract's own barding.py in the untouched R42 scene: armature 2.5e-6 m, after shrinkwrap 7.8 mm, hind).
skin_rest_error = {n: float(np.abs(ref_after[n][0] - ref_before[n][0]).max()) for n in armor}
d = {n: np.linalg.norm(ref_after[n][1] - ref_before[n][1], axis=1) for n in armor}
shrinkwrap_flip = {n: {'max_mm': float(d[n].max() * 1000), 'vertices_over_1mm': int((d[n] > 1e-3).sum())} for n in armor}
print('## trunk skin', skin, 'armature-stage rest change', skin_rest_error, 'after shrinkwrap', shrinkwrap_flip, flush=True)
assert max(skin_rest_error.values()) < 5e-4, skin_rest_error   # sub-millimetre: float32 rounding of solved rest coordinates
for ob in armor.values():
    ob.vertex_groups.new(name='R50_Upper_Sewn_Attachment')   # R53 native_physics refills it from the source group
    for x in ob.modifiers:
        if x.type in ['SUBSURF', 'SOLIDIFY']: x.show_viewport = x.show_render = False

samples = {n: [] for n in ARMOR}; topology = {}; templates = {}
collider_samples = {n: [] for n in COLLIDERS}; collider_faces = {}
for phase in range(PERIOD):
    t = phase * SECONDS / PERIOD
    m['pose'](t, 'riding', upper_t=UPPER_T)
    for name, ob in armor.items():
        q, f = evaluated(ob); samples[name].append(q)
        if phase == 0:
            topology[name] = f
            dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg); me.transform(e.matrix_world)
            obj = bpy.data.objects.new('R50_Template_' + name, me); scene.collection.objects.link(obj); obj.hide_render = True
            for i, slot in enumerate(ob.material_slots):
                if i < len(obj.material_slots): obj.material_slots[i].link = 'DATA'; obj.material_slots[i].material = slot.material
            for g in ob.vertex_groups:
                if obj.vertex_groups.get(g.name) is None: obj.vertex_groups.new(name=g.name)
            templates[name] = obj
        assert q.shape == samples[name][0].shape and f == topology[name], ('Changing armour topology', name, phase)
    for label, obs in COLLIDERS.items():
        qs = []; fs = []; offset = 0
        for o in obs:
            q, f = evaluated(o); qs.append(q); fs.extend(tuple(i + offset for i in row) for row in f); offset += len(q)
        collider_samples[label].append(np.concatenate(qs))
        if phase == 0: collider_faces[label] = fs
        assert np.concatenate(qs).shape == collider_samples[label][0].shape
    print('## gallop capture', phase + 1, 'of', PERIOD, flush=True)

out = {'cloth_' + n: np.array(v) for n, v in samples.items()}
out.update({'collider_' + n: np.array(v) for n, v in collider_samples.items()})
out.update({'r50_before_' + n: np.array(v) for n, v in before_samples.items()})
np.savez_compressed(W / 'capture.npz', **out)
(W / 'capture_topology.json').write_text(json.dumps({'topology': topology, 'collider_faces': collider_faces}))
tpl_path = W / 'Captured_Gallop_R51_Templates.blend'
bpy.data.libraries.write(str(tpl_path), set(templates.values()), path_remap='ABSOLUTE', compress=True)
receipt = {
    'variant': VARIANT, 'samples': PERIOD, 'fps': 40, 'period_seconds': SECONDS,
    'phase_times_s': [i * SECONDS / PERIOD for i in range(PERIOD)],
    'lower': 'riding_shot_r80.lower(s, t, 0) = Border Rider Horse_Gallop, 32 native phases',
    'upper': f'riding_shot_r80.upper(s, {UPPER_T}) held for every phase (loopable colliders)',
    'armor': ARMOR, 'templates': {n: o.name for n, o in templates.items()}, 'templates_blend': str(tpl_path),
    'armor_vertices': {n: len(samples[n][0]) for n in ARMOR}, 'armor_faces': {n: len(topology[n]) for n in ARMOR},
    'collider_sources': {k: [o.name for o in v] for k, v in COLLIDERS.items()},
    'collider_vertices': {k: int(collider_samples[k][0].shape[0]) for k in COLLIDERS},
    'collider_faces': {k: len(v) for k, v in collider_faces.items()},
    'barding_collider_binding': binding, 'liner_faces': liner_faces, 'trunk_skin': skin, 'trunk_skin_armature_stage_rest_change_m': skin_rest_error, 'trunk_skin_shrinkwrap_flip_at_rest': shrinkwrap_flip,
    'armor_world_bbox_phase0': {n: [samples[n][0].min(0).tolist(), samples[n][0].max(0).tolist()] for n in ARMOR},
    'mameluke_sha256': ms.MAM_SHA, 'back_carry': m['back_carry'], 'rest_matrix_error': m['rest_matrix_error'],
    'cache_root': str(W)}
assert ms.sha(ms.MAM) == ms.MAM_SHA
(HERE / 'capture_receipt.json').write_text(json.dumps(receipt, indent=1))
print('## gallop inputs saved', json.dumps({k: receipt[k] for k in ('armor_vertices', 'collider_vertices')}), flush=True)
