"""Re-bake with disclosed shaping goals after weak-support cloth collapse."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit
import cloth as frozen
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

p=argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(a.scene)=='277699604f56723a988f2e44cf7fca0d3e681a4084aa968696e30e6c8133d867'
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s=bpy.context.scene
bank=json.loads(s['r12_bank'])
collision=bpy.data.collections['R29 actual equipped surfaces']
effectors=bpy.data.collections['R29 steady headwind only']
for o in s.objects:
    for m in o.modifiers:
        if m.type in ('CLOTH','COLLISION'):
            m.show_viewport=m.show_render=False
for o in list(collision.objects):
    if not o.name.startswith('R29 collider | '):
        collision.objects.unlink(o)
for o in collision.objects:
    o.hide_viewport=False
    o.hide_set(False)
    for m in o.modifiers:
        if m.type=='COLLISION':
            m.show_viewport=True
report={}
arrays={}
for role,name,floor in (('shoulder mantle','R29 native detailed shoulder mantle',.40),
                        ('back cape','R29 native source-grid back cape',.30)):
    original=bpy.data.objects[name]
    control=original.copy()
    control.data=original.data.copy()
    s.collection.objects.link(control)
    control.name='R29 guided native '+role
    control.hide_render=True
    control.hide_viewport=False
    control.hide_set(False)
    oldcloth=next(m for m in original.modifiers if m.type=='CLOTH')
    for m in list(control.modifiers):
        control.modifiers.remove(m)
    n=len(control.data.vertices)
    oldpin=original.vertex_groups[oldcloth.settings.vertex_group_mass]
    pin=control.vertex_groups[oldpin.name]
    weights=[]
    for v in control.data.vertices:
        weight=next(g.weight for g in v.groups if g.group==pin.index)
        weight=max(weight,floor)
        pin.add([v.index],weight,'REPLACE')
        weights.append(weight)
    weights=np.array(weights)
    fixed=weights==1
    assert fixed.any() and (weights<1).any()
    mod=control.modifiers.new('R29 guided native cloth','CLOTH')
    def copy(src,dst):
        for prop in src.bl_rna.properties:
            if prop.is_readonly or prop.type in ('POINTER','COLLECTION') or prop.identifier=='rna_type':
                continue
            try:
                setattr(dst,prop.identifier,getattr(src,prop.identifier))
            except (AttributeError,TypeError,ValueError):
                pass
    copy(oldcloth.settings,mod.settings)
    copy(oldcloth.collision_settings,mod.collision_settings)
    copy(oldcloth.settings.effector_weights,mod.settings.effector_weights)
    mod.settings.vertex_group_mass=pin.name
    mod.settings.effector_weights.collection=effectors
    mod.collision_settings.collection=collision
    mod.point_cache.frame_start=-47
    mod.point_cache.frame_end=144
    mod.point_cache.use_disk_cache=True
    mod.point_cache.name='r29_guided_'+role.replace(' ','_')
    s.frame_set(-47)
    bpy.context.preferences.filepaths.save_version=0
    s['r12_bank']=json.dumps(bank)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/'native_setup.blend'),compress=True)
    def progress(scene,*unused):
        if scene.frame_current%12==0:
            print('GUIDED',role,scene.frame_current,flush=True)
    bpy.app.handlers.frame_change_post.append(progress)
    begin=time.monotonic()
    bpy.context.view_layer.objects.active=control
    with bpy.context.temp_override(object=control,active_object=control,point_cache=mod.point_cache):
        bpy.ops.ptcache.bake(bake=True)
    bpy.app.handlers.frame_change_post.remove(progress)
    assert mod.point_cache.is_baked
    raw=[]
    for f in range(1,145):
        s.frame_set(f)
        points,_=fit.evaluated(control)
        raw.append(np.array(points))
    raw=np.array(raw)
    assert np.isfinite(raw).all() and np.abs(raw).max()<10
    mod.show_viewport=mod.show_render=False
    base=[]
    for f in range(1,145):
        s.frame_set(f)
        points,_=fit.evaluated(control)
        base.append(np.array(points))
    base=np.array(base)
    detail=raw
    if role=='back cape':
        dense=bpy.data.objects['R29 native detailed back cape']
        dense_keys=list(dense.data.shape_keys.key_blocks)[1:]
        anchors=np.array([[v.co[:] for v in key.data] for key in dense_keys])[::2]
        assert anchors.shape==(144,5265,3)
        control.data.calc_loop_triangles()
        triangles=np.array([t.vertices[:] for t in control.data.loop_triangles])
        tree=BVHTree.FromPolygons(base[0].tolist(),triangles.tolist(),all_triangles=True)
        indices=[]
        embedding=[]
        for co in anchors[0]:
            q,normal,index,d=tree.find_nearest(Vector(co))
            assert index is not None and d<.02
            first,second,third=[Vector(v) for v in base[0,triangles[index]]]
            w=barycentric_transform(q,first,second,third,Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))
            indices.append(triangles[index])
            embedding.append(tuple(w))
        indices=np.array(indices)
        embedding=np.array(embedding)
        detail=[]
        for f,co in enumerate(raw):
            before=base[f,indices]
            after=co[indices]
            before_q=np.einsum('vix,vi->vx',before,embedding)
            after_q=np.einsum('vix,vi->vx',after,embedding)
            local=np.einsum('vxi,vx->vi',frozen.basis(before),anchors[f]-before_q)
            local[:,2]=np.clip(local[:,2],-.002,.002)
            detail.append(after_q+np.einsum('vxi,vi->vx',frozen.basis(after),local))
        detail=np.array(detail)
    garment,display,values=frozen.freeze(s,bank,role,detail,'R29 guided frozen')
    if role=='shoulder mantle':
        collision.objects.link(garment)
        m=garment.modifiers.new('R29 cape against guided thin mantle','COLLISION')
        garment.collision.thickness_outer=.004
        garment.collision.thickness_inner=.004
        garment.collision.cloth_friction=.05
        garment.collision.use_culling=False
    values.update(native_vertices=n,fixed_neckline_vertices=int(fixed.sum()),minimum_shaping_goal=floor,
        maximum_native_departure_m=float(np.linalg.norm(raw-base,axis=2).max()),
        collar_error_max_m=float(np.linalg.norm(raw[:,fixed]-base[:,fixed],axis=2).max()),
        bake_seconds=time.monotonic()-begin,native_baked=True,
        quality=mod.settings.quality,collision_quality=mod.collision_settings.collision_quality)
    report[role]=values
    arrays[role+'::raw']=raw.astype(np.float32)
    arrays[role+'::anchors']=base.astype(np.float32)
    arrays[role+'::display']=display
    arrays[role+'::fixed']=fixed
    arrays[role+'::weights']=weights
    np.savez_compressed(a.out/'native_samples.npz',frames=np.arange(1,145),**arrays)
    print('GUIDED_GARMENT',role,json.dumps(values),flush=True)
for o in s.objects:
    for m in o.modifiers:
        if m.type in ('CLOTH','COLLISION'):
            m.show_viewport=m.show_render=False
s['r12_bank']=json.dumps(bank)
s['r29_cloth']=json.dumps(dict(method='Native detailed mantle and cage cape, supported panels, frozen display',
                               frames=[1,144],physics_frozen=True,headwind=[0,1,0]))
s.frame_start=1
s.frame_end=144
s.frame_set(1)
candidate=a.out/'crusader_mount_cloth_r29.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
receipt=dict(state='PROPOSED',source_sha256='0e4ced71adf2b8018adc267924f518dc79adedf33444019f7883c22ea413384d',
    weak_support_candidate_sha256=sha(a.scene),candidate=candidate.name,candidate_sha256=sha(candidate),
    samples_sha256=sha(a.out/'native_samples.npz'),method='Guided native detailed mantle and native cape grid; bounded triangle-frame cape detail',
    frames=[1,144],fps=24,garments=report,
    colliders=[dict(source=o.name[len('R29 collider | '):],proxy=o.name) for o in collision.objects if o.name.startswith('R29 collider | ')],
    wind=dict(direction=[0,1,0],strength=12,response=.06,noise=0),
    limitations=['Supported panel goals, not unconstrained or calibrated real fabric',
                 'Cape detail is cage-transported with 2 mm bounded normal detail, not full-resolution native simulation',
                 'Surface contacts, material preservation and full visual review pending; no whole action approval or install'])
(a.out/'build.json').write_text(json.dumps(receipt,indent=2))
print('GUIDED_FROZEN',json.dumps(receipt),flush=True)
