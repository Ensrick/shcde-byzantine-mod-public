"""Transport detailed offsets in the simulated triangle frame, not world axes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
import numpy as np

sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
p=argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--samples',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--normal-limit',type=float,default=.004)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert 0<a.normal_limit<=.008
a.out.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
scene=bpy.context.scene
bank=json.loads(scene['r12_bank'])
data=np.load(a.samples)
arrays={}
report={}


def basis(vertices):
    tangent=vertices[:,1]-vertices[:,0]
    normal=np.cross(tangent,vertices[:,2]-vertices[:,0])
    assert np.linalg.norm(tangent,axis=1).min()>1e-7
    assert np.linalg.norm(normal,axis=1).min()>1e-10
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    return np.stack((tangent,np.cross(normal,tangent),normal),axis=2)


for role in ('shoulder mantle','back cape'):
    original=bpy.data.objects[bank['copies']['Hospitaller R11 | '+role]]
    indices=data[role+'::embedding_indices']
    weights=data[role+'::embedding_weights']
    fixed=np.sum(weights*(indices<(29 if role=='shoulder mantle' else 41)),axis=1)>.999
    raw=data[role+'::raw'].astype(float)
    anchors=data[role+'::anchors'].astype(float)
    source=data[role+'::source'].astype(float)
    before=data[role+'::display'].astype(float)
    after=[]
    offset_max=[]
    for frame in range(144):
        source_triangles=anchors[frame][indices]
        native_triangles=raw[frame][indices]
        rest_projection=np.einsum('vix,vi->vx',source_triangles,weights)
        native_projection=np.einsum('vix,vi->vx',native_triangles,weights)
        source_basis=basis(source_triangles)
        native_basis=basis(native_triangles)
        local=np.einsum('vxi,vx->vi',source_basis,source[frame]-rest_projection)
        offset_max.append(float(np.max(np.abs(local[:,2]))))
        # Bound the detail's normal offset inside the existing native collision
        # margin. This is a deliberate display-shell correction, not raw physics.
        local[:,2]=np.clip(local[:,2],-a.normal_limit,a.normal_limit)
        co=native_projection+np.einsum('vxi,vi->vx',native_basis,local)
        half=len(co)//2
        center=(co[:half]+co[half:])/2
        separation=source[frame,:half]-source[frame,half:]
        sign=np.sign(np.einsum('vx,vx->v',separation,source_basis[:half,:,2]))
        sign[sign==0]=1
        normal=native_basis[:half,:,2]*sign[:,None]
        shell_half=.002 if role=='shoulder mantle' else .0015
        co[:half]=center+normal*shell_half
        co[half:]=center-normal*shell_half
        co[fixed]=before[frame,fixed]
        after.append(co)
    after=np.array(after)
    obj=original.copy()
    obj.data=original.data.copy()
    scene.collection.objects.link(obj)
    obj.name='R23 transported '+role
    obj.animation_data_clear()
    obj.shape_key_clear()
    for modifier in list(obj.modifiers):
        obj.modifiers.remove(modifier)
    obj.data.vertices.foreach_set('co',after[0].astype(np.float32).ravel())
    obj.shape_key_add(name='Basis')
    obj.data.shape_keys.use_relative=False
    for frame,co in enumerate(after,1):
        key=obj.shape_key_add(name=f'R23 transported detailed surface {frame:03d}')
        key.interpolation='KEY_LINEAR'
        key.data.foreach_set('co',co.astype(np.float32).ravel())
        obj.data.shape_keys.eval_time=key.frame
        obj.data.shape_keys.keyframe_insert('eval_time',frame=frame)
    obj.data.shape_keys.animation_data.action.name='R23 | mount | transported detail '+role
    for layer in obj.data.shape_keys.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation='LINEAR'
    original.hide_render=True
    obj.hide_render=False
    bank['copies']['Hospitaller R11 | '+role]=obj.name
    arrays[role+'::display']=after.astype(np.float32)
    arrays[role+'::before']=before.astype(np.float32)
    arrays[role+'::embedding_indices']=indices
    arrays[role+'::embedding_weights']=weights
    report[role]=dict(maximum_source_normal_offset_m=max(offset_max),normal_limit_m=a.normal_limit,
        display_shell_thickness_m=.004 if role=='shoulder mantle' else .003,
        maximum_display_correction_m=float(np.linalg.norm(after-before,axis=2).max()),
        fixed_vertices=int(fixed.sum()),fixed_maximum_change_m=float(np.linalg.norm(after[:,fixed]-before[:,fixed],axis=2).max()))
scene['r12_bank']=json.dumps(bank)
scene['r23_transport']=json.dumps(dict(method='native triangle-frame detail transport with bounded normal offset',
    native_physics_rebaked=False,normal_limit_m=a.normal_limit,frames=[1,144]))
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
candidate=a.out/'crusader_mount_cleanup_r23.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
samples=a.out/'cleanup_samples.npz'
np.savez_compressed(samples,frames=np.arange(1,145),**arrays)
(a.out/'build.json').write_text(json.dumps(dict(state='PROPOSED',source_sha256=sha(a.scene),
    source_samples_sha256=sha(a.samples),candidate=candidate.name,candidate_sha256=sha(candidate),
    samples_sha256=sha(samples),method='Authored detailed-surface transport on unchanged native cage samples',
    garments=report,frames=[1,144],fps=24),indent=2))
print('TRANSPORT',json.dumps(report),flush=True)
