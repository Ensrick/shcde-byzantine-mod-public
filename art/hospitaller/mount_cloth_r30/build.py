"""Cape-only native trial: sewn edge, free panels, separate frozen evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/'mount_cloth_r29'))
sys.path.insert(0, str(here.parent/'mounted_posture_r14'))
import bpy
import cloth as frozen
import fit
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--samples', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--total-mass', type=float, required=True)
p.add_argument('--bend', type=float, default=.003)
p.add_argument('--wind-response', type=float, required=True)
p.add_argument('--no-object-collision', action='store_true',
               help='Diagnostic control only; never a production cape')
p.add_argument('--inherit-material-settings', action='store_true',
               help='Preserve original mass/stiffness/damping; change only lower cape goals')
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.scene) == 'e36a6592d52b28a6da118bdcc3aff485fb05e1dca75b6924cd635f880376237c'
assert sha(a.samples) == '677dce48e19cf323b94e12de238aaab8671627e9adcfe7f0014fe3c682d83dfd'
recipe_sha = sha(Path(__file__))
a.out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
bank = json.loads(s['r12_bank'])
mantle = bpy.data.objects[bank['copies']['Hospitaller R11 | shoulder mantle']]
for o in s.objects:
    for mod in o.modifiers:
        if mod.type in ('CLOTH', 'COLLISION'):
            mod.show_viewport = mod.show_render = False
collision = bpy.data.collections['R29 actual equipped surfaces']
for o in list(collision.objects):
    if not o.name.startswith('R29 collider | ') and o != mantle:
        collision.objects.unlink(o)
for o in collision.objects:
    o.hide_viewport = False
    o.hide_set(False)
    for mod in o.modifiers:
        if mod.type == 'COLLISION':
            mod.show_viewport = True
effectors = bpy.data.collections.new('R30 single constant headwind')
s.collection.children.link(effectors)
source_fields = [o for o in bpy.data.collections['R29 steady headwind only'].objects
                 if o.field and o.field.type == 'WIND']
assert len(source_fields) == 1
wind = source_fields[0].copy()
effectors.objects.link(wind)
wind.name = 'R30 constant +Y headwind'
wind.field.strength = 12
wind.field.noise = 0

source = bpy.data.objects['R29 guided native back cape']
oldcloth = next(m for m in source.modifiers if m.type == 'CLOTH')
control = source.copy()
control.data = source.data.copy()
s.collection.objects.link(control)
control.name = 'R30 free native back cape'
control.hide_render = True
control.hide_viewport = False
control.hide_set(False)
for mod in list(control.modifiers):
    control.modifiers.remove(mod)
n = len(control.data.vertices)
assert n == 1353
pin = control.vertex_groups[oldcloth.settings.vertex_group_mass]
weights = np.zeros(n)
weights[:41] = 1
weights[41:82] = .45 if a.inherit_material_settings else .35
for i, weight in enumerate(weights):
    pin.add([i], float(weight), 'REPLACE')
fixed = weights == 1
assert fixed.sum() == 41 and (weights == 0).sum() == 1271
mod = control.modifiers.new('R30 free cape native cloth', 'CLOTH')


def copy_settings(src, dst):
    for prop in src.bl_rna.properties:
        if prop.is_readonly or prop.type in ('POINTER', 'COLLECTION') or prop.identifier == 'rna_type':
            continue
        try:
            setattr(dst, prop.identifier, getattr(src, prop.identifier))
        except (AttributeError, TypeError, ValueError):
            pass


copy_settings(oldcloth.settings, mod.settings)
copy_settings(oldcloth.collision_settings, mod.collision_settings)
copy_settings(oldcloth.settings.effector_weights, mod.settings.effector_weights)
cs = mod.settings
cs.vertex_group_mass = pin.name
if a.inherit_material_settings:
    assert abs(cs.mass*n-a.total_mass) < .001
    assert abs(cs.effector_weights.wind-a.wind_response) < .00001
else:
    cs.mass = a.total_mass/n
    cs.bending_stiffness = a.bend
    cs.bending_damping = .5
    cs.air_damping = 1
    cs.tension_damping = cs.compression_damping = cs.shear_damping = 2
cs.effector_weights.collection = effectors
cs.effector_weights.wind = a.wind_response
mod.collision_settings.collection = collision
mod.collision_settings.use_collision = not a.no_object_collision
mod.point_cache.frame_start = -47
mod.point_cache.frame_end = 144
mod.point_cache.use_disk_cache = True
mod.point_cache.name = 'r30_free_cape'
settings = dict(mass_per_vertex=cs.mass, total_solver_mass=cs.mass*n,
    old_mass_per_vertex=oldcloth.settings.mass, old_total_solver_mass=oldcloth.settings.mass*n,
    bending_stiffness=cs.bending_stiffness, wind_response=cs.effector_weights.wind,
    air_damping=cs.air_damping, spring_damping=cs.tension_damping,
    bending_damping=cs.bending_damping, gravity_weight=cs.effector_weights.gravity,
    dynamic_rest_mesh=cs.use_dynamic_mesh,
    object_collision=mod.collision_settings.use_collision,
    inherited_material_settings=a.inherit_material_settings,
    quality=cs.quality, collision_quality=mod.collision_settings.collision_quality,
    fully_sewn=int(fixed.sum()), soft_seam=41, genuinely_unpinned=int((weights == 0).sum()))
assert abs(settings['total_solver_mass']-a.total_mass) < .001
assert settings['genuinely_unpinned'] > .9*n
s.frame_set(-47)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'native_setup.blend'), compress=True)
(a.out/'setup.json').write_text(json.dumps(settings, indent=2)+'\n')
print('FREE_SETUP', json.dumps(settings), flush=True)


def progress(scene, *unused):
    if scene.frame_current % 12 == 0:
        print('FREE_CAPE', scene.frame_current, flush=True)


bpy.app.handlers.frame_change_post.append(progress)
begin = time.monotonic()
bpy.context.view_layer.objects.active = control
with bpy.context.temp_override(object=control, active_object=control, point_cache=mod.point_cache):
    bpy.ops.ptcache.bake(bake=True)
bpy.app.handlers.frame_change_post.remove(progress)
assert mod.point_cache.is_baked
raw = []
for f in range(1,145):
    s.frame_set(f)
    points, _ = fit.evaluated(control)
    raw.append(np.array(points))
raw = np.array(raw)
assert np.isfinite(raw).all() and np.abs(raw).max() < 10
mod.show_viewport = mod.show_render = False
base = []
for f in range(1,145):
    s.frame_set(f)
    points, _ = fit.evaluated(control)
    base.append(np.array(points))
base = np.array(base)
assert np.linalg.norm(raw[:,fixed]-base[:,fixed],axis=2).max() < .001

dense = bpy.data.objects['R29 native detailed back cape']
anchors = np.array([[v.co[:] for v in key.data] for key in list(dense.data.shape_keys.key_blocks)[1:]])[::2]
assert anchors.shape == (144,5265,3)
control.data.calc_loop_triangles()
triangles = np.array([t.vertices[:] for t in control.data.loop_triangles])
tree = BVHTree.FromPolygons(base[0].tolist(),triangles.tolist(),all_triangles=True)
indices, embedding = [], []
for co in anchors[0]:
    q, normal, index, distance = tree.find_nearest(Vector(co))
    assert index is not None and distance < .02
    first, second, third = [Vector(v) for v in base[0,triangles[index]]]
    weight = barycentric_transform(q,first,second,third,Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))
    indices.append(triangles[index])
    embedding.append(tuple(weight))
indices, embedding = np.array(indices), np.array(embedding)
detail = []
for f, co in enumerate(raw):
    before, after = base[f,indices], co[indices]
    before_q = np.einsum('vix,vi->vx',before,embedding)
    after_q = np.einsum('vix,vi->vx',after,embedding)
    local = np.einsum('vxi,vx->vi',frozen.basis(before),anchors[f]-before_q)
    local[:,2] = np.clip(local[:,2],-.002,.002)
    detail.append(after_q+np.einsum('vxi,vi->vx',frozen.basis(after),local))
garment, display, shell = frozen.freeze(s,bank,'back cape',np.array(detail),'R30 frozen free')
arrays = dict(np.load(a.samples))
arrays.update({'back cape::raw':raw.astype(np.float32), 'back cape::anchors':base.astype(np.float32),
               'back cape::weights':weights, 'back cape::fixed':fixed, 'back cape::display':display})
np.savez_compressed(a.out/'native_samples.npz',**arrays)
for o in s.objects:
    for modifier in o.modifiers:
        if modifier.type in ('CLOTH','COLLISION'):
            modifier.show_viewport = modifier.show_render = False
s['r12_bank'] = json.dumps(bank)
s.frame_start = 1
s.frame_end = 144
s.frame_set(1)
candidate = a.out/'crusader_free_cape_r30.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
receipt = dict(state='DIAGNOSTIC' if a.no_object_collision else 'PROPOSED',
    source_sha256=sha(a.scene),candidate_sha256=sha(candidate),
    samples_sha256=sha(a.out/'native_samples.npz'), recipe_sha256=recipe_sha,
    method='Cape-only seam-pinned native trial',
    settings=settings,shell=shell,bake_seconds=time.monotonic()-begin,
    colliders=[dict(source=o.name[len('R29 collider | '):],proxy=o.name) for o in collision.objects
               if o.name.startswith('R29 collider | ')],
    protected='Source mantle/body/equipment/materials copied without edits; fresh preservation audit required',
    limitations=['Mass/material coefficients are local design assumptions, not calibrated real fabric',
                 'Cape detail is transported from native grid; full-resolution contact is separately measured',
                 'Free panels and successful baking are not author approval'])
(a.out/'build.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('FROZEN_FREE_CAPE',json.dumps(receipt),flush=True)
