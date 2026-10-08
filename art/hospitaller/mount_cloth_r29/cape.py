"""Reuse detailed mantle bake; forward-simulate a bounded cape cage and freeze."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import bpy
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

p=argparse.ArgumentParser()
p.add_argument('--setup',type=Path,required=True)
p.add_argument('--mantle-samples',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--prepare-receipt',type=Path)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if a.prepare_receipt:
    prepared=json.loads(a.prepare_receipt.read_text())
    assert prepared['source_sha256']=='0e4ced71adf2b8018adc267924f518dc79adedf33444019f7883c22ea413384d'
    assert sha(a.setup)==prepared['setup_sha256']
    assert sha(a.mantle_samples)==prepared['mantle_samples_sha256']
else:
    assert sha(a.setup)=='25416716260470009345c6996cc1b05511ffe2994e6df43f16d2dc9655f0486f'
    assert sha(a.mantle_samples)=='b844f20feb51495cca73125a9738f2cb9f37d350cbfa305ef2207d7754b58c62'
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.setup))
s=bpy.context.scene
for o in s.objects:
    for m in o.modifiers:
        if m.type in ('CLOTH','COLLISION'):
            m.show_viewport=m.show_render=False
bank=json.loads(s['r12_bank'])
native=np.load(a.mantle_samples)
arrays={name:native[name] for name in native.files}
collision=bpy.data.collections['R29 actual equipped surfaces']
effectors=bpy.data.collections['R29 steady headwind only']
report={}


def linear(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation='LINEAR'


def add_keys(o,frames,coords,label):
    o.shape_key_add(name='Basis')
    o.data.shape_keys.use_relative=False
    for f,co in zip(frames,coords):
        key=o.shape_key_add(name=f'{label} {f:.1f}')
        key.interpolation='KEY_LINEAR'
        key.data.foreach_set('co',np.asarray(co,dtype=np.float32).ravel())
        o.data.shape_keys.eval_time=key.frame
        o.data.shape_keys.keyframe_insert('eval_time',frame=float(f))
    o.data.shape_keys.animation_data.action.name='R29 | '+label
    linear(o.data.shape_keys.animation_data.action)


def freeze(role,midpoints):
    old=bpy.data.objects[bank['copies']['Hospitaller R11 | '+role]]
    protected=bpy.data.objects['R24 chest-carried '+role]
    n=len(protected.data.vertices)//2
    source=np.array([tuple(v.co) for v in protected.data.shape_keys.key_blocks[1].data])
    half=np.linalg.norm(source[:n]-source[n:],axis=1)/2
    assert np.isfinite(half).all() and .0002<half.min() and half.max()<.0025, ('Protected shell measurements changed',role,float(half.min()),float(half.max()))
    faces=[tuple(f.vertices) for f in protected.data.polygons if max(f.vertices)<n]
    triangles=np.array([(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)])
    display=[]
    for co in midpoints:
        normal=np.zeros_like(co)
        tri=co[triangles]
        norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        for c in range(3):
            np.add.at(normal,triangles[:,c],norm)
        normal/=np.maximum(np.linalg.norm(normal,axis=1),1e-12)[:,None]
        display.append(np.r_[co+normal*half[:,None],co-normal*half[:,None]])
    display=np.array(display,dtype=np.float32)
    obj=protected.copy()
    obj.data=protected.data.copy()
    s.collection.objects.link(obj)
    obj.name='R29 frozen fitted native '+role
    obj.parent=None
    obj.matrix_world=Matrix.Identity(4)
    obj.animation_data_clear()
    obj.shape_key_clear()
    for mod in list(obj.modifiers):
        obj.modifiers.remove(mod)
    obj.data.vertices.foreach_set('co',display[0].ravel())
    add_keys(obj,np.arange(1,145),display,'frozen fitted native '+role)
    obj.hide_render=False
    obj.hide_viewport=False
    obj.hide_set(False)
    old.hide_render=True
    bank['copies']['Hospitaller R11 | '+role]=obj.name
    arrays[role+'::display']=display
    report[role]=dict(half_shell_thickness_m=[float(half.min()),float(half.max())],
                      display_vertices=len(obj.data.vertices),source_uv_material_coordinates_preserved=True)
    return obj


mantle=freeze('shoulder mantle',arrays['shoulder mantle::raw'])
for o in list(collision.objects):
    if not o.name.startswith('R29 collider | '):
        collision.objects.unlink(o)
collision.objects.link(mantle)
m=mantle.modifiers.new('R29 cape against current thin mantle','COLLISION')
mantle.collision.thickness_outer=.004
mantle.collision.thickness_inner=.004
mantle.collision.cloth_friction=.05
mantle.collision.use_culling=False
for o in collision.objects:
    o.hide_viewport=False
    o.hide_set(False)
    for mod in o.modifiers:
        if mod.type=='COLLISION':
            mod.show_viewport=True

original=bpy.data.objects['R29 native detailed back cape']
coarse_source=bpy.data.objects['Hospitaller back cape']
n=len(coarse_source.data.vertices)
assert n==1353
anchors=[]
for key in list(original.data.shape_keys.key_blocks)[1:]:
    anchors.append(np.array([tuple(v.co) for v in key.data]))
anchors=np.array(anchors)
assert anchors.shape==(287,5265,3)
seed=anchors[0,:n]
faces=[tuple(f.vertices) for f in coarse_source.data.polygons]
mesh=bpy.data.meshes.new('R29 cape native source grid')
mesh.from_pydata(seed.tolist(),[],faces)
control=bpy.data.objects.new('R29 native source-grid back cape',mesh)
s.collection.objects.link(control)
control.hide_render=True
add_keys(control,np.arange(1,144.001,.5),anchors[:,:n],'cape source-grid anchors')
mesh.calc_loop_triangles()
triangles=np.array([t.vertices[:] for t in mesh.loop_triangles])
tree=BVHTree.FromPolygons(seed.tolist(),triangles.tolist(),all_triangles=True)
indices=[]
weights=[]
distance=[]
for co in anchors[0]:
    q,normal,index,d=tree.find_nearest(Vector(co))
    assert index is not None
    first,second,third=[Vector(v) for v in seed[triangles[index]]]
    weight=barycentric_transform(q,first,second,third,Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))
    indices.append(triangles[index])
    weights.append(tuple(weight))
    distance.append(d)
indices=np.array(indices)
weights=np.array(weights)
assert max(distance)<.06
pins=np.full(n,.04)
pins[:41]=1
pins[41:82]=.45
pins[82:123]=.10
group=control.vertex_groups.new(name='R29 cape sewn edge and weak shaping')
for i,w in enumerate(pins):
    group.add([i],float(w),'REPLACE')
cloth=control.modifiers.new('R29 cape source-grid native cloth','CLOTH')
cs=cloth.settings
cs.quality=24
cs.mass=.35
cs.vertex_group_mass=group.name
cs.pin_stiffness=3
cs.goal_friction=20
cs.air_damping=8
cs.tension_stiffness=cs.compression_stiffness=30
cs.shear_stiffness=12
cs.bending_stiffness=.15
cs.tension_damping=cs.compression_damping=cs.shear_damping=8
cs.bending_damping=2
cs.use_dynamic_mesh=False
cs.effector_weights.collection=effectors
cs.effector_weights.wind=.06
cs.effector_weights.turbulence=0
cc=cloth.collision_settings
cc.collection=collision
cc.use_collision=cc.use_self_collision=True
cc.collision_quality=16
cc.distance_min=.008
cc.self_distance_min=.0015
cc.friction=cc.self_friction=.05
cloth.point_cache.frame_start=-47
cloth.point_cache.frame_end=144
cloth.point_cache.use_disk_cache=True
cloth.point_cache.name='r29_cape_source_grid'
s.frame_set(-47)
bpy.context.preferences.filepaths.save_version=0
s['r12_bank']=json.dumps(bank)
bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'native_setup.blend'),compress=True)
def progress(scene,*unused):
    if scene.frame_current%12==0:
        print('CAPE_BAKE',scene.frame_current,flush=True)
bpy.app.handlers.frame_change_post.append(progress)
begin=time.monotonic()
bpy.context.view_layer.objects.active=control
with bpy.context.temp_override(object=control,active_object=control,point_cache=cloth.point_cache):
    bpy.ops.ptcache.bake(bake=True)
bpy.app.handlers.frame_change_post.remove(progress)
assert cloth.point_cache.is_baked
raw=[]
for f in range(1,145):
    s.frame_set(f)
    points,_=fit.evaluated(control)
    raw.append(np.array(points))
raw=np.array(raw)
assert np.isfinite(raw).all() and np.abs(raw).max()<10
cloth.show_viewport=cloth.show_render=False


def basis(tri):
    tangent=tri[:,1]-tri[:,0]
    normal=np.cross(tangent,tri[:,2]-tri[:,0])
    tangent/=np.maximum(np.linalg.norm(tangent,axis=1),1e-12)[:,None]
    normal/=np.maximum(np.linalg.norm(normal,axis=1),1e-12)[:,None]
    return np.stack((tangent,np.cross(normal,tangent),normal),axis=2)


detail=[]
max_normal=0
for f,co in enumerate(raw):
    before=anchors[f*2,:n][indices]
    after=co[indices]
    before_q=np.einsum('vix,vi->vx',before,weights)
    after_q=np.einsum('vix,vi->vx',after,weights)
    local=np.einsum('vxi,vx->vi',basis(before),anchors[f*2]-before_q)
    max_normal=max(max_normal,float(np.abs(local[:,2]).max()))
    local[:,2]=np.clip(local[:,2],-.002,.002)
    detail.append(after_q+np.einsum('vxi,vi->vx',basis(after),local))
detail=np.array(detail)
freeze('back cape',detail)
arrays['back cape::raw']=raw.astype(np.float32)
arrays['back cape::anchors']=anchors[::2,:n].astype(np.float32)
arrays['back cape::fixed']=pins==1
arrays['back cape::weights']=pins
arrays['back cape::detailed_midsurface']=detail.astype(np.float32)
report['back cape'].update(native_vertices=n,display_cage_normal_limit_m=.002,
    original_detail_normal_offset_max_m=max_normal,embedding_distance_max_m=max(distance),
    collar_error_max_m=float(np.linalg.norm(raw[:,:41]-anchors[::2,:41],axis=2).max()),
    maximum_native_departure_m=float(np.linalg.norm(raw-anchors[::2,:n],axis=2).max()),
    native_baked=True,bake_seconds=time.monotonic()-begin)
for o in s.objects:
    for mod in o.modifiers:
        if mod.type in ('CLOTH','COLLISION'):
            mod.show_viewport=mod.show_render=False
s['r12_bank']=json.dumps(bank)
s['r29_cloth']=json.dumps(dict(method='Detailed native mantle; native source-grid cape with bounded triangle-frame detail',
                               frames=[1,144],physics_frozen=True,headwind=[0,1,0]))
s.frame_start=1
s.frame_end=144
s.frame_set(1)
samples=a.out/'native_samples.npz'
np.savez_compressed(samples,frames=np.arange(1,145),**{k:v for k,v in arrays.items() if k!='frames'})
candidate=a.out/'crusader_mount_cloth_r29.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
colliders=[dict(source=o.name[len('R29 collider | '):],proxy=o.name) for o in collision.objects
           if o.name.startswith('R29 collider | ')]
receipt=dict(state='PROPOSED',source_sha256='0e4ced71adf2b8018adc267924f518dc79adedf33444019f7883c22ea413384d',
    setup_input_sha256=sha(a.setup),mantle_samples_input_sha256=sha(a.mantle_samples),candidate=candidate.name,
    candidate_sha256=sha(candidate),samples_sha256=sha(samples),frames=[1,144],fps=24,
    method='Detailed mantle raw native samples retained; native cage cape with bounded detail frame transport',
    garments=report,colliders=colliders,wind=dict(direction=[0,1,0],strength=12,response=.06,noise=0),
    limitations=['Detailed cape is cage-transported, not full-resolution native simulation',
                 'Weak shaping springs and original coarse total solver mass, not calibrated real fabric',
                 'Original display thickness retained separately from native midsurfaces',
                 'Fresh saved contacts/production visual review pending; no whole action approval or install'])
(a.out/'build.json').write_text(json.dumps(receipt,indent=2))
print('CAPE_FROZEN',json.dumps(receipt),flush=True)
