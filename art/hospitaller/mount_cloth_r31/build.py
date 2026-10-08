"""Cape-only Cotton material control on the exact rejected R30 assembly."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'mount_cloth_r29'))
sys.path.insert(0,str(here.parent/'mounted_posture_r14'))
import bpy
import cloth as frozen
import fit
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

p = argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--samples',type=Path,required=True)
p.add_argument('--preset',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--exclude-sewn-contacts',action='store_true')
p.add_argument('--sewn-yoke-rows',type=int,default=1)
p.add_argument('--contact-vector-response',action='store_true')
p.add_argument('--collide-sewn-yoke-self',action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.scene) == '14e32d1b8bcd6ca85cf1db452f0d7b1a79cc8b83e8668bd9f283894c336d8234'
assert sha(a.samples) == '88beafa700d7e8d15e50cf280f612377897c1ff9bf7fd0daa067be4b20ea3507'
recipe_sha = sha(Path(__file__))
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
bank = json.loads(s['r12_bank'])
for obj in s.objects:
    for mod in obj.modifiers:
        if mod.type in ('CLOTH','COLLISION'):
            mod.show_viewport = mod.show_render = False
collision = bpy.data.collections['R29 actual equipped surfaces']
collider_receipts = [dict(source=o.name[len('R29 collider | '):],proxy=o.name)
                     for o in collision.objects if o.name.startswith('R29 collider | ')]
if a.contact_vector_response:
    original_collision = collision
    collision = bpy.data.collections.new('R31 contact-vector equipped surfaces')
    s.collection.children.link(collision)
    collider_receipts = []
    for original in original_collision.objects:
        proxy = original.copy()
        collision.objects.link(proxy)
        proxy.hide_render = True
        proxy.collision.use_normal = False
        assert original.collision.use_normal
        if original.name.startswith('R29 collider | '):
            collider_receipts.append(dict(source=original.name[len('R29 collider | '):],proxy=proxy.name))
for obj in collision.objects:
    obj.hide_viewport = False
    obj.hide_set(False)
    for mod in obj.modifiers:
        if mod.type == 'COLLISION':
            mod.show_viewport = True
source = bpy.data.objects['R30 free native back cape']
oldcloth = next(m for m in source.modifiers if m.type == 'CLOTH')
control = source.copy()
control.data = source.data.copy()
s.collection.objects.link(control)
control.name = 'R31 native material cape'
control.hide_render = True
control.hide_viewport = False
control.hide_set(False)
for mod in list(control.modifiers):
    control.modifiers.remove(mod)
mod = control.modifiers.new('R31 native Cotton cape','CLOTH')

def copy_settings(src,dst):
    for prop in src.bl_rna.properties:
        if prop.is_readonly or prop.type in ('POINTER','COLLECTION') or prop.identifier == 'rna_type':
            continue
        try:
            setattr(dst,prop.identifier,getattr(src,prop.identifier))
        except (AttributeError,TypeError,ValueError):
            pass

copy_settings(oldcloth.settings,mod.settings)
copy_settings(oldcloth.collision_settings,mod.collision_settings)
copy_settings(oldcloth.settings.effector_weights,mod.settings.effector_weights)
cs = mod.settings
preset = {}
for statement in ast.parse(a.preset.read_text()).body:
    if not isinstance(statement,ast.Assign):
        continue
    target = ast.unparse(statement.targets[0])
    assert target.startswith('bpy.context.cloth.settings.')
    name = statement.targets[0].attr
    value = ast.literal_eval(statement.value)
    preset[name] = value
    setattr(cs,name,value)
assert preset['mass'] == .3 and preset['air_damping'] == 1
cs.quality = oldcloth.settings.quality
cs.bending_damping = .5
cs.effector_weights.collection = bpy.data.collections['R30 single constant headwind']
mod.collision_settings.collection = collision
arrays = dict(np.load(a.samples))
weights = arrays['back cape::weights']
fixed = arrays['back cape::fixed']
assert len(weights) == 1353 and fixed.sum() == 41 and (weights == 0).sum() == 1271
assert 1 <= a.sewn_yoke_rows <= 5
if a.sewn_yoke_rows > 1:
    assert a.exclude_sewn_contacts
    weights = np.zeros(1353)
    weights[:41*a.sewn_yoke_rows] = 1
    weights[41*a.sewn_yoke_rows:41*(a.sewn_yoke_rows+1)] = .45
    fixed = weights == 1
    pin = control.vertex_groups[cs.vertex_group_mass]
    for index,weight in enumerate(weights):
        pin.add([index],float(weight),'REPLACE')
if a.exclude_sewn_contacts:
    group = control.vertex_groups.new(name='R31 sewn contact exclusions')
    group.add(np.flatnonzero(fixed).tolist(),1,'REPLACE')
    mod.collision_settings.vertex_group_self_collisions = '' if a.collide_sewn_yoke_self else group.name
    mod.collision_settings.vertex_group_object_collisions = group.name
mod.point_cache.frame_start = -47
mod.point_cache.frame_end = 144
mod.point_cache.name = 'r31_cotton_cape'
mod.point_cache.use_disk_cache = True
settings = dict(preset=preset,preset_sha256=sha(a.preset),mass_per_vertex=cs.mass,
    total_solver_mass=cs.mass*len(weights),quality=cs.quality,bending_damping=cs.bending_damping,
    air_damping=cs.air_damping,wind_response=cs.effector_weights.wind,
    object_collision=mod.collision_settings.use_collision,self_collision=mod.collision_settings.use_self_collision,
    collision_distance_m=mod.collision_settings.distance_min,
    self_distance_m=mod.collision_settings.self_distance_min,
    collision_quality=mod.collision_settings.collision_quality,
    sewn_contact_exclusion=a.exclude_sewn_contacts,sewn_yoke_rows=a.sewn_yoke_rows,
    contact_vector_response=a.contact_vector_response,
    sewn_yoke_self_collision=a.collide_sewn_yoke_self,
    fixed_points=int(fixed.sum()),free_points=int((weights == 0).sum()))
assert settings['object_collision'] and settings['self_collision']
bpy.context.preferences.filepaths.save_version = 0
s.frame_set(-47)
bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'native_setup.blend'),compress=True)
(a.out/'setup.json').write_text(json.dumps(settings,indent=2)+'\n')
print('R31_SETUP',json.dumps(settings),flush=True)

def progress(scene,*unused):
    if scene.frame_current % 24 == 0:
        print('R31_NATIVE',scene.frame_current,flush=True)

bpy.app.handlers.frame_change_post.append(progress)
begin = time.monotonic()
bpy.context.view_layer.objects.active = control
with bpy.context.temp_override(object=control,active_object=control,point_cache=mod.point_cache):
    bpy.ops.ptcache.bake(bake=True)
bpy.app.handlers.frame_change_post.remove(progress)
assert mod.point_cache.is_baked
raw = []
for frame in range(1,145):
    s.frame_set(frame)
    points,_ = fit.evaluated(control)
    raw.append(np.array(points))
raw = np.array(raw)
assert np.isfinite(raw).all() and np.abs(raw).max() < 10
mod.show_viewport = mod.show_render = False
base = []
for frame in range(1,145):
    s.frame_set(frame)
    points,_ = fit.evaluated(control)
    base.append(np.array(points))
base = np.array(base)
assert np.linalg.norm(raw[:,fixed]-arrays['back cape::anchors'][:,fixed],axis=2).max() < .001
dense = bpy.data.objects['R29 native detailed back cape']
anchors = np.array([[v.co[:] for v in key.data] for key in list(dense.data.shape_keys.key_blocks)[1:]])[::2]
assert anchors.shape == (144,5265,3)
control.data.calc_loop_triangles()
triangles = np.array([t.vertices[:] for t in control.data.loop_triangles])
tree = BVHTree.FromPolygons(base[0].tolist(),triangles.tolist(),all_triangles=True)
indices,embedding = [],[]
for co in anchors[0]:
    q,normal,index,distance = tree.find_nearest(Vector(co))
    assert index is not None and distance < .02
    v0,v1,v2 = [Vector(v) for v in base[0,triangles[index]]]
    weight = barycentric_transform(q,v0,v1,v2,Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))
    indices.append(triangles[index])
    embedding.append(tuple(weight))
indices,embedding = np.array(indices),np.array(embedding)
detail = []
for frame,co in enumerate(raw):
    before,after = base[frame,indices],co[indices]
    before_q = np.einsum('vix,vi->vx',before,embedding)
    after_q = np.einsum('vix,vi->vx',after,embedding)
    local = np.einsum('vxi,vx->vi',frozen.basis(before),anchors[frame]-before_q)
    local[:,2] = np.clip(local[:,2],-.002,.002)
    detail.append(after_q+np.einsum('vxi,vi->vx',frozen.basis(after),local))
garment,display,shell = frozen.freeze(s,bank,'back cape',np.array(detail),'R31 frozen material')
arrays.update({'back cape::raw':raw.astype(np.float32),'back cape::anchors':base.astype(np.float32),
               'back cape::display':display,'back cape::fixed':fixed,'back cape::weights':weights})
np.savez_compressed(a.out/'native_samples.npz',**arrays)
for obj in s.objects:
    for modifier in obj.modifiers:
        if modifier.type in ('CLOTH','COLLISION'):
            modifier.show_viewport = modifier.show_render = False
s['r12_bank'] = json.dumps(bank)
s.frame_start = 1
s.frame_end = 144
s.frame_set(1)
candidate = a.out/'crusader_mount_cape_r31.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
receipt = dict(state='PROPOSED',source_sha256=sha(a.scene),candidate_sha256=sha(candidate),
    samples_sha256=sha(a.out/'native_samples.npz'),recipe_sha256=recipe_sha,settings=settings,
    shell=shell,bake_seconds=time.monotonic()-begin,
    colliders=collider_receipts,
    method='Native material control, original coarse-grid/detail transport retained',
    limitations=['Cotton coefficients are a solver baseline, not calibrated garment weight',
                 'Full preservation/contact/visual checks required; bake success is not approval'])
(a.out/'build.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('R31_FROZEN',json.dumps(receipt),flush=True)
