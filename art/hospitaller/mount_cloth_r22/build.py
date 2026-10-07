"""Native transfer cloth on source cages; freeze into unchanged detailed surfaces."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--preroll',type=int,default=48)
parser.add_argument('--quality',type=int,default=12)
parser.add_argument('--guided',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected={'mount':'21cfd4c334234fe9a8dedd61cfafb9a98e64eded0a614f29966447b4a791cdc3',
          'dismount':'76670268b435aeca77f5f15e2695ef59a1e33c9c04a22062b92a84f329c41c33'}
args.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(args.source))
scene=bpy.context.scene
info=json.loads(scene['r21_motion'])
action=info['action']
assert sha(args.source)==expected[action]
bank=json.loads(scene['r12_bank'])
rig=bpy.data.objects['Templar']
for obj in scene.objects:
    obj.hide_viewport=False
    obj.hide_set(False)
for obj in scene.objects:
    for m in obj.modifiers:
        if m.type in ('CLOTH','COLLISION'):
            m.show_viewport=m.show_render=False
scene.frame_set(1)
bpy.context.view_layer.update()
start=1-args.preroll
scene.frame_start=start
scene.frame_end=144
collision_group=bpy.data.collections.new('R22 actual equipped collision surfaces')
scene.collection.children.link(collision_group)
garment_names=[bank['copies'][f'Hospitaller R11 | {role}'] for role in ('shoulder mantle','back cape')]
colliders=[]
for obj in list(scene.objects):
    if obj.type!='MESH' or obj.hide_render or obj.name in garment_names:
        continue
    if 'lance' in obj.name.lower() or 'swallowtail' in obj.name.lower() or len(obj.data.vertices)<20:
        continue
    modifier=obj.modifiers.new('R22 transfer cloth collision','COLLISION')
    obj.collision.use_culling=False
    obj.collision.use_normal=True
    obj.collision.thickness_outer=.004
    obj.collision.thickness_inner=.004
    obj.collision.cloth_friction=.05
    collision_group.objects.link(obj)
    colliders.append(dict(name=obj.name,vertices=len(obj.data.vertices)))
assert any(c['name']=='R21 | transfer body and dependent drape' for c in colliders)
assert any(c['name']=='R21 | sheathed longsword carrier' for c in colliders)
assert any('saddle' in c['name'].lower() for c in colliders)
assert any(c['name']=='Kenchoo_Body_CC0_Gaits_PROOF' for c in colliders)
bpy.ops.object.effector_add(type='WIND',location=(0,-4,2))
wind=bpy.context.object
wind.name='R22 gentle forward headwind, no noise'
wind.rotation_euler=Vector((0,1,0)).to_track_quat('Z','Y').to_euler()
wind.field.strength=8
wind.field.noise=0
wind.hide_render=True
effectors=bpy.data.collections.new('R22 isolated headwind')
scene.collection.children.link(effectors)
effectors.objects.link(wind)


def world_points(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    points=np.array([tuple(ev.matrix_world @ v.co) for v in mesh.vertices])
    ev.to_mesh_clear()
    return points


def linear(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation='LINEAR'


reports={}
arrays={}
for role,control_name,columns in (('shoulder mantle','Hospitaller shoulder mantle',29),
                                  ('back cape','Hospitaller back cape',41)):
    original=bpy.data.objects[bank['copies'][f'Hospitaller R11 | {role}']]
    source_control=bpy.data.objects[control_name]
    n=len(source_control.data.vertices)
    assert n in (377,1353)
    assert len(original.data.vertices)==2*(1425 if n==377 else 5265)
    control=source_control.copy()
    control.data=source_control.data.copy()
    scene.collection.objects.link(control)
    control.name=f'R22 native {role} control'
    control.parent=None
    control.animation_data_clear()
    control.shape_key_clear()
    control.matrix_world=original.matrix_world.copy()
    control.vertex_groups.clear()
    for m in list(control.modifiers):
        control.modifiers.remove(m)
    for g in original.vertex_groups:
        control.vertex_groups.new(name=g.name)
    for v,source in zip(control.data.vertices,original.data.vertices):
        v.co=source.co
        for g in source.groups:
            control.vertex_groups[g.group].add([v.index],g.weight,'REPLACE')
    control.hide_render=True
    arm=control.modifiers.new('R22 same rider anchors','ARMATURE')
    arm.object=rig
    control.data.update()
    scene.frame_set(1)
    bpy.context.view_layer.update()
    seed=world_points(control)
    dense_seed=world_points(original)
    assert np.max(np.linalg.norm(seed-dense_seed[:n],axis=1))<1e-5
    control.data.calc_loop_triangles()
    triangles=np.array([t.vertices[:] for t in control.data.loop_triangles])
    tree=BVHTree.FromPolygons([Vector(p) for p in seed],triangles.tolist(),all_triangles=True)
    indices=[]
    embedding=[]
    distance=[]
    for p in dense_seed:
        location,normal,index,d=tree.find_nearest(Vector(p))
        assert index is not None
        a,b,c=map(Vector,seed[triangles[index]])
        w=barycentric_transform(location,a,b,c,Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))
        indices.append(triangles[index])
        embedding.append(tuple(w))
        distance.append(d)
    indices=np.array(indices)
    embedding=np.array(embedding)
    assert max(distance)<.15,('Cage embedding too far',role,max(distance))
    pins=control.vertex_groups.new(name='R22 sewn collar and graded support')
    weights=np.zeros(n)
    weights[:columns]=1
    weights[columns:2*columns]=.65
    weights[2*columns:3*columns]=.25
    if role=='shoulder mantle':
        for row in range(1,8):
            weights[row*columns]=weights[(row+1)*columns-1]=.65
            weights[row*columns+1]=weights[(row+1)*columns-2]=.25
    if args.guided:
        depth=(np.arange(n)//columns)/(n//columns-1)
        support=(.70-.30*depth) if role=='shoulder mantle' else (.60-.30*depth)
        weights=np.maximum(weights,support)
    for i,w in enumerate(weights):
        if w:
            pins.add([i],float(w),'REPLACE')
    exclude=control.vertex_groups.new(name='R22 sewn collar collision exclusion')
    exclude.add(list(range(columns)),1,'REPLACE')
    cloth=control.modifiers.new('R22 native cloth','CLOTH')
    s=cloth.settings
    s.quality=args.quality
    s.mass=.30 if role=='shoulder mantle' else .35
    s.vertex_group_mass=pins.name
    s.pin_stiffness=3 if args.guided else 10
    s.goal_friction=40 if args.guided else 20
    s.air_damping=10 if args.guided else 8
    s.tension_stiffness=s.compression_stiffness=30
    s.shear_stiffness=12
    s.bending_stiffness=(4 if role=='shoulder mantle' else 5) if args.guided else (2 if role=='shoulder mantle' else 3)
    s.tension_damping=s.compression_damping=s.shear_damping=8
    s.bending_damping=8
    s.use_dynamic_mesh=False
    s.effector_weights.collection=effectors
    s.effector_weights.wind=.06
    s.effector_weights.turbulence=0
    cc=cloth.collision_settings
    cc.collection=collision_group
    cc.use_collision=cc.use_self_collision=True
    cc.collision_quality=12 if args.guided else 8
    cc.distance_min=.008
    cc.self_distance_min=.006
    cc.friction=cc.self_friction=.05
    cc.vertex_group_object_collisions=exclude.name
    cloth.point_cache.frame_start=start
    cloth.point_cache.frame_end=144
    cloth.point_cache.use_disk_cache=True
    cloth.point_cache.name='r22_'+action+'_'+role.replace(' ','_')
    bpy.context.preferences.filepaths.save_version=0
    scene.frame_set(start)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/f'{action}_native.blend'),compress=True)
    def progress(scene,*unused):
        if scene.frame_current%12==0:
            print('NATIVE',role,scene.frame_current,flush=True)
    bpy.app.handlers.frame_change_post.append(progress)
    bpy.context.view_layer.objects.active=control
    before=time.monotonic()
    with bpy.context.temp_override(object=control,active_object=control,point_cache=cloth.point_cache):
        bpy.ops.ptcache.bake(bake=True)
    bpy.app.handlers.frame_change_post.remove(progress)
    assert cloth.point_cache.is_baked
    print('BAKED',role,round(time.monotonic()-before,1),flush=True)
    raw=[]
    base=[]
    source_dense=[]
    for f in range(1,145):
        scene.frame_set(f)
        raw.append(world_points(control))
        source_dense.append(world_points(original))
    cloth.show_viewport=False
    for f in range(1,145):
        scene.frame_set(f)
        base.append(world_points(control))
    cloth.show_viewport=True
    raw=np.array(raw)
    base=np.array(base)
    source_dense=np.array(source_dense)
    assert np.isfinite(raw).all() and np.abs(raw).max()<10
    delta=raw-base
    dense=source_dense+np.einsum('fvik,vi->fvk',delta[:,indices],embedding)
    assert np.isfinite(dense).all()
    garment=original.copy()
    garment.data=original.data.copy()
    scene.collection.objects.link(garment)
    garment.name=f'R22 frozen {role}'
    garment.parent=None
    garment.animation_data_clear()
    garment.shape_key_clear()
    garment.matrix_world.identity()
    for m in list(garment.modifiers):
        garment.modifiers.remove(m)
    garment.data.vertices.foreach_set('co',dense[0].astype(np.float32).ravel())
    garment.shape_key_add(name='Basis')
    garment.data.shape_keys.use_relative=False
    for f,co in enumerate(dense,1):
        key=garment.shape_key_add(name=f'R22 native sample {f:03d}')
        key.interpolation='KEY_LINEAR'
        key.data.foreach_set('co',co.astype(np.float32).ravel())
        garment.data.shape_keys.eval_time=key.frame
        garment.data.shape_keys.keyframe_insert('eval_time',frame=f)
    garment.data.shape_keys.animation_data.action.name=f'R22 | {action} | frozen {role}'
    linear(garment.data.shape_keys.animation_data.action)
    garment.data.update()
    original.hide_render=True
    garment.hide_render=False
    bank['copies'][f'Hospitaller R11 | {role}']=garment.name
    control.hide_render=True
    cloth.show_viewport=cloth.show_render=False
    if role=='shoulder mantle':
        collision=garment.modifiers.new('R22 cape against frozen native mantle','COLLISION')
        garment.collision.use_culling=False
        garment.collision.use_normal=True
        garment.collision.thickness_outer=.004
        garment.collision.cloth_friction=.05
        collision_group.objects.link(garment)
    reports[role]=dict(control_vertices=n,display_vertices=len(dense[0]),full_pins=columns,
        embedding_distance_max_m=max(distance),native_baked=True,
        displacement_max_m=float(np.linalg.norm(delta,axis=2).max()),
        collar_target_error_max_m=float(np.linalg.norm(delta[:,:columns],axis=2).max()),
        final_velocity_rms_m_s=float(np.sqrt(np.mean(np.sum(np.diff(raw[-12:],axis=0)**2,axis=2)))*24),
        native_quality=s.quality,collision_quality=cc.collision_quality,guided_support=args.guided,
        minimum_support_weight=float(weights.min()),goal_friction=s.goal_friction,pin_stiffness=s.pin_stiffness)
    arrays[role+'::raw']=raw.astype(np.float32)
    arrays[role+'::anchors']=base.astype(np.float32)
    arrays[role+'::source']=source_dense.astype(np.float32)
    arrays[role+'::display']=dense.astype(np.float32)
    arrays[role+'::embedding_indices']=indices
    arrays[role+'::embedding_weights']=embedding
    np.savez_compressed(args.out/'native_samples.npz',**arrays)
    print('GARMENT_RESULT',role,json.dumps(reports[role]),flush=True)
for obj in scene.objects:
    for m in obj.modifiers:
        if m.type in ('CLOTH','COLLISION'):
            m.show_viewport=m.show_render=False
scene['r12_bank']=json.dumps(bank)
scene['r22_cloth']=json.dumps(dict(method='Native coarse cages with fixed detailed-surface displacement embedding',
    frames=[1,144],preroll_frames=args.preroll,physics_frozen=True,headwind=[0,1,0]))
info['cloth']='R22 native cage samples frozen into detailed cloth, full contact review pending'
scene['r21_motion']=json.dumps(info)
scene.frame_start=1
scene.frame_end=144
scene.frame_set(1)
candidate=args.out/f'crusader_{action}_cloth_r22.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
receipt=dict(state='PROPOSED',source_sha256=sha(args.source),candidate=candidate.name,candidate_sha256=sha(candidate),
    native_samples_sha256=sha(args.out/'native_samples.npz'),action=action,frames=[1,144],fps=24,
    garments=reports,colliders=colliders,cloth=dict(headwind=[0,1,0],strength=8,response=.06,noise=0,
        cache=[start,144],quality=args.quality,collision_quality=12 if args.guided else 8,
        goal_friction=40 if args.guided else 20,guided_support=args.guided),
    limitations=['Coarse native cage with displacement embedding, not full-resolution native simulation',
        'No fitted contact correction or enforced mounted-end drape match',
        'Complete frozen-scene contacts and visual review pending; no installation'])
(args.out/'build.json').write_text(json.dumps(receipt,indent=2))
print('FROZEN_RESULT',json.dumps(receipt),flush=True)
