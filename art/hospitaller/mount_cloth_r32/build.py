"""Start mounting cloth from the actual standing drape, not a seated envelope."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'mount_cloth_r29'))
sys.path.insert(0, str(here.parent / 'mounted_posture_r14'))
import bpy
import cloth as frozen
import fit
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--standing', type=Path, required=True)
p.add_argument('--samples', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--prepare-only', action='store_true')
p.add_argument('--correct-rest', action='store_true')
p.add_argument('--cape-only', action='store_true')
p.add_argument('--cape-seam-only', action='store_true')
p.add_argument('--fit-entry', action='store_true')
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(a.scene) == '736fccd430a4316f89f9279d0946f4064371464e36e54816cf23fb5d33a858f2'
standing = dict(np.load(a.standing))
inventory = json.loads(a.standing.with_name('inventory.json').read_text())
assert inventory['source_sha256'] == '0225670a38d15b4764506618b2eeccde210908f0ec43acee6f32ca2d5e6ec0c0'
assert inventory['frame'] == 241
a.out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
bank = json.loads(s['r12_bank'])
for obj in s.objects:
    for mod in obj.modifiers:
        if mod.type in ('CLOTH', 'COLLISION'):
            mod.show_viewport = mod.show_render = False
rig = bpy.data.objects[inventory['rig']]
frames = np.arange(1,144.001,.5)
transforms = []
for frame in frames:
    s.frame_set(int(frame), subframe=float(frame % 1))
    transforms.append(np.array(rig.matrix_world @ rig.pose.bones['mixamorig:Spine2'].matrix)
                      @ np.linalg.inv(standing['frame::Spine2']))
transforms = np.array(transforms)

def transport(points):
    return np.einsum('fij,vj->fvi', transforms[:,:3,:3], points) + transforms[:,None,:3,3]

def keys(obj, values, label):
    obj.shape_key_add(name='Basis')
    obj.data.shape_keys.use_relative = False
    for frame,co in zip(frames,values):
        key = obj.shape_key_add(name=f'{label} {frame:05.1f}')
        key.interpolation = 'KEY_LINEAR'
        key.data.foreach_set('co', co.astype(np.float32).ravel())
        obj.data.shape_keys.eval_time = key.frame
        obj.data.shape_keys.keyframe_insert('eval_time',frame=float(frame))
    obj.data.shape_keys.animation_data.action.name = label
    frozen.linear(obj.data.shape_keys.animation_data.action)

def copy_settings(src,dst):
    for prop in src.bl_rna.properties:
        if prop.is_readonly or prop.type in ('POINTER','COLLECTION') or prop.identifier == 'rna_type':
            continue
        try:
            setattr(dst,prop.identifier,getattr(src,prop.identifier))
        except (AttributeError,TypeError,ValueError):
            pass

collision = bpy.data.collections.new('R32 current equipped surfaces')
s.collection.children.link(collision)
colliders = []
for old in bpy.data.collections['R29 actual equipped surfaces'].objects:
    if not old.name.startswith('R29 collider | '):
        continue
    proxy = old.copy()
    collision.objects.link(proxy)
    proxy.hide_render = True
    proxy.hide_viewport = False
    proxy.hide_set(False)
    proxy.collision.use_normal = False
    for mod in proxy.modifiers:
        if mod.type == 'COLLISION':
            mod.show_viewport = True
    colliders.append(dict(source=old.name[len('R29 collider | '):],proxy=proxy.name))
assert len(colliders) == 34
mantle_source = None
if a.cape_only:
    mantle_source = bpy.data.objects[bank['copies']['Hospitaller R11 | shoulder mantle']]
    proxy = mantle_source.copy()
    proxy.name = 'R32 actual unchanged mantle contact'
    collision.objects.link(proxy)
    proxy.hide_render = True
    proxy.hide_viewport = False
    proxy.hide_set(False)
    proxy.collision.use_normal = False
    for mod in proxy.modifiers:
        if mod.type == 'COLLISION':
            mod.show_viewport = True
    assert any(m.type == 'COLLISION' and m.show_viewport for m in proxy.modifiers)
old_cloth = next(m for m in bpy.data.objects['R31 native material cape'].modifiers if m.type == 'CLOTH')
arrays, reports = dict(np.load(a.samples)), {}
original_bank = dict(bank['copies'])
start = time.monotonic()
for role in (('back cape',) if a.cape_only else ('shoulder mantle', 'back cape')):
    prefix = 'Hospitaller ' + role
    display_prefix = prefix + ' | baked display'
    coarse = standing[display_prefix + '::coarse']
    faces = standing[display_prefix + '::coarse_faces']
    source_dense = standing[display_prefix]
    n = len(source_dense) // 2
    midsurface = (source_dense[:n] + source_dense[n:]) / 2
    entry_fit = []
    if a.fit_entry and role == 'back cape':
        s.frame_set(1)
        seed_world = transport(midsurface)[0]
        points = [Vector(point) for point in seed_world]
        template = bpy.data.objects['R24 chest-carried back cape']
        surface_faces = [tuple(face.vertices) for face in template.data.polygons if max(face.vertices)<n]
        direction = Vector(transforms[0,:3,:3] @ np.array((0,1,0)))
        direction.z = 0
        direction.normalize()
        names = ['R21 | transfer body and dependent drape',
                 'R21 | sheathed longsword carrier','R21 | sheathed SwordBlade_low',
                 'R21 | sheathed SwordGrip_low','R21 | sheathed SwordGuard_low','R21 | sheathed SwordPommel_low',
                 bank['copies']['Hospitaller R11 | shoulder mantle']]
        for name in names:
            other,other_faces = fit.evaluated(bpy.data.objects[name])
            result = fit.clear_surface(points,surface_faces,other,other_faces,direction,step=.003,iterations=60)
            entry_fit.append(dict(source=name,**result))
        moved = np.array(points)-seed_world
        print('R32_INITIAL_FIT',json.dumps(dict(contacts=entry_fit,maximum_move_m=float(np.linalg.norm(moved,axis=1).max()),
            collar_move_m=float(np.linalg.norm(moved[:41],axis=1).max()))),flush=True)
        assert np.abs(moved[:,2]).max()<1e-6
        assert np.linalg.norm(moved,axis=1).max()<.4
        assert np.linalg.norm(moved[:41],axis=1).max()<.06, 'Stop an unbounded collar displacement'
        assert not any(row['after'] for row in entry_fit), 'Unresolved initial contacts: do not bake this fit'
        inverse = np.linalg.inv(transforms[0])
        midsurface = np.array(points) @ inverse[:3,:3].T + inverse[:3,3]
    if a.correct_rest:
        # The display's original-vertex prefix is a smooth current surface,
        # unlike the noisier pre-Smooth native sample. Do not use its folds as
        # the material's unstressed spring lengths.
        coarse = midsurface[:len(coarse)]
    anchors = transport(coarse)
    detailed_anchors = transport(midsurface)
    mesh = bpy.data.meshes.new('R32 standing rest ' + role)
    control = bpy.data.objects.new('R32 native standing ' + role,mesh)
    s.collection.objects.link(control)
    mesh.from_pydata(anchors[0].tolist(), [], faces.tolist())
    control.hide_render = True
    keys(control,anchors,'R32 sewn standing-frame tracks ' + role)
    if a.correct_rest:
        rest = transport(standing[prefix+'::coarse'])[0]
        control.data.shape_keys.key_blocks['Basis'].data.foreach_set('co',rest.astype(np.float32).ravel())
    weights = standing[prefix + '::pins']
    if role == 'back cape' and a.cape_seam_only:
        weights = np.zeros(len(coarse))
        weights[:41] = 1
        weights[41:82] = .45
    assert len(weights) == len(coarse)
    fixed = weights == 1
    pin = control.vertex_groups.new(name='R32 original standing attachment')
    for index,weight in enumerate(weights):
        if weight:
            pin.add([index],float(weight),'REPLACE')
    exclusion = control.vertex_groups.new(name='R32 hard-sewn object exclusions')
    exclusion.add(np.flatnonzero(fixed).tolist(),1,'REPLACE')
    mod = control.modifiers.new('R32 native standing-pattern cloth','CLOTH')
    mod.show_viewport = mod.show_render = False
    copy_settings(old_cloth.settings,mod.settings)
    copy_settings(old_cloth.collision_settings,mod.collision_settings)
    copy_settings(old_cloth.settings.effector_weights,mod.settings.effector_weights)
    cs, cc = mod.settings, mod.collision_settings
    cs.vertex_group_mass = pin.name
    cs.mass = .23 if role == 'shoulder mantle' else .3
    if a.correct_rest:
        cs.rest_shape_key = control.data.shape_keys.key_blocks['Basis']
    cc.collection = collision
    cc.vertex_group_self_collisions = ''
    cc.vertex_group_object_collisions = exclusion.name
    cc.distance_min = .006
    cs.effector_weights.collection = bpy.data.collections['R30 single constant headwind']
    mod.point_cache.frame_start = 1
    mod.point_cache.frame_end = 144
    mod.point_cache.use_disk_cache = True
    mod.point_cache.name = 'r32_' + role.replace(' ','_')
    assert cs.use_dynamic_mesh is False and cc.use_collision and cc.use_self_collision
    s.frame_set(1)
    # Closest-triangle embedding retains existing detail/UV topology without a
    # seated-envelope correction or post-simulation collision projection.
    mesh.calc_loop_triangles()
    triangles = np.array([t.vertices[:] for t in mesh.loop_triangles])
    tree = BVHTree.FromPolygons(anchors[0].tolist(),triangles.tolist(),all_triangles=True)
    indices, embedding, distances = [], [], []
    for co in detailed_anchors[0]:
        q,normal,index,distance = tree.find_nearest(Vector(co))
        assert index is not None
        v0,v1,v2 = [Vector(v) for v in anchors[0,triangles[index]]]
        weight = barycentric_transform(q,v0,v1,v2,Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))
        indices.append(triangles[index])
        embedding.append(tuple(weight))
        distances.append(distance)
    indices, embedding = np.array(indices), np.array(embedding)
    print('R32_DETAIL_EMBEDDING',role,min(distances),max(distances),flush=True)
    assert max(distances) < .12
    if a.prepare_only:
        raw = anchors[::2].copy()
    else:
        mod.show_viewport = True
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(a.out/('native_' + role.replace(' ','_') + '.blend')),compress=True)
        def progress(scene,*unused):
            if scene.frame_current % 24 == 0:
                print('R32_NATIVE',role,scene.frame_current,flush=True)
        bpy.app.handlers.frame_change_post.append(progress)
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
        mod.show_viewport = False
    detail = []
    for frame,co in enumerate(raw):
        before,after = anchors[2*frame,indices],co[indices]
        before_q = np.einsum('vix,vi->vx',before,embedding)
        after_q = np.einsum('vix,vi->vx',after,embedding)
        local = np.einsum('vxi,vx->vi',frozen.basis(before),detailed_anchors[2*frame]-before_q)
        detail.append(after_q+np.einsum('vxi,vi->vx',frozen.basis(after),local))
    garment,display,shell = frozen.freeze(s,bank,role,np.array(detail),'R32 frozen standing-pattern')
    if role == 'shoulder mantle':
        collision.objects.link(garment)
        mantle_contact = garment.modifiers.new('R32 moving standing-pattern mantle contact','COLLISION')
        mantle_contact.show_viewport = True
        mantle_contact.show_render = False
        garment.collision.thickness_outer = .003
        garment.collision.cloth_friction = .05
        garment.collision.use_culling = False
        garment.collision.use_normal = False
    arrays.update({role+'::raw':raw.astype(np.float32),role+'::anchors':anchors[::2].astype(np.float32),
        role+'::display':display,role+'::fixed':fixed,role+'::weights':weights})
    reports[role] = dict(native_vertices=len(coarse),display_vertices=len(display[0]),shell=shell,
        fixed_points=int(fixed.sum()),free_points=int((weights == 0).sum()),
        frame1_native_seed_error_m=float(np.linalg.norm(raw[0]-anchors[0],axis=1).max()),
        frame1_midpoint_standing_error_m=float(np.linalg.norm(np.array(detail)[0]-detailed_anchors[0],axis=1).max()),
        embedding_max_distance_m=max(distances),native_object=control.name)
    reports[role]['original_rest_shape_key'] = a.correct_rest
    reports[role]['entry_fit'] = entry_fit
    print('R32_GARMENT',role,json.dumps(reports[role]),flush=True)
for obj in s.objects:
    for mod in obj.modifiers:
        if mod.type in ('CLOTH','COLLISION'):
            mod.show_viewport = mod.show_render = False
s['r12_bank'] = json.dumps(bank)
s.frame_start,s.frame_end = 1,144
s.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
candidate = a.out/'crusader_mount_standing_drape_r32.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
np.savez_compressed(a.out/'native_samples.npz',**arrays)
receipt = dict(state='DIAGNOSTIC standing-frame transport' if a.prepare_only else 'PROPOSED',
    source_sha256=sha(a.scene),standing_source_sha256=inventory['source_sha256'],
    standing_geometry_sha256=sha(a.standing),candidate_sha256=sha(candidate),
    samples_sha256=sha(a.out/'native_samples.npz'),recipe_sha256=sha(Path(__file__)),
    garments=reports,colliders=colliders,bake_seconds=time.monotonic()-start,
    cape_only=a.cape_only,cape_seam_only=a.cape_seam_only,
    unchanged_mantle_contact_source=mantle_source.name if mantle_source else None,
    fitted_entry=a.fit_entry,
    method='Exact standing seed, original standing pins, native actual-surface contacts; no post-bake fitted clearance',
    limitations=['Native material solver values are not calibrated garment weight',
                 'Human action unchanged; complete rendered acceptance remains separate'])
(a.out/'build.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('R32_FROZEN',json.dumps(receipt),flush=True)
