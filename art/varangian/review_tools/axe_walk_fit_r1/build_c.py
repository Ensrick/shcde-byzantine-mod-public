"""Bounded connected shoulder-cloth following, added over preserved baked keys."""
import bpy,sys,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from geometry import surface
x=json.loads((S/'manifest_b.json').read_text());assert sha(x['candidate'])==x['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];source=np.load(S/'source_motion.npz');u=x['bone_order'].index('upperarm_l');samples={n:[] for n in x['cloth']};counts={n:len(bpy.data.objects[n].data.shape_keys.key_blocks) for n in x['cloth']};maximum=0.;support={n:set() for n in x['cloth']}
def smooth(v):
    v=np.clip(v,0,1);return v*v*(3-2*v)
shells=[]
for n in x['cloth']:
    for m in bpy.data.objects[n].modifiers:
        assert m.type=='SOLIDIFY','Unmapped cloth topology modifier'
        shells.append((m,m.show_viewport,m.show_render));m.show_viewport=False
bpy.context.view_layer.update()
for i in range(121):
    f=i/2;sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();before=source['world'][i,u];after=np.array(rig.matrix_world@rig.pose.bones['upperarm_l'].matrix);delta=after@np.linalg.inv(before)
    for n in x['cloth']:
        o=bpy.data.objects[n];g=surface(o);v=g['v'];weight=smooth((v[:,0]-.06)/.12)*smooth((v[:,2]-1.20)/.15)*smooth((1.68-v[:,2])/.13)
        moved=v@delta[:3,:3].T+delta[:3,3];world=(moved-v)*weight[:,None];maximum=max(maximum,float(np.max(np.linalg.norm(world,axis=1))));assert maximum<=.04
        local=world@np.linalg.inv(np.array(o.matrix_world)[:3,:3]).T;assert len(local)==len(o.data.vertices),'Source cloak topology modifiers require explicit mapping'
        samples[n].append(local);support[n].update(np.flatnonzero(np.linalg.norm(local,axis=1)>1e-8).tolist())
for m,viewport,render in shells:m.show_viewport=viewport;m.show_render=render
bpy.context.view_layer.update()
for n,bank in samples.items():
    o=bpy.data.objects[n];keys=o.data.shape_keys;assert keys.use_relative
    if keys.animation_data and keys.animation_data.action:keys.animation_data.action=keys.animation_data.action.copy()
    basis=np.array([v.co for v in keys.key_blocks[0].data],dtype=np.float32)
    for i,local in enumerate(bank):
        k=o.shape_key_add(name=f'Axe walk shoulder follow {i:03}',from_mix=False);k.data.foreach_set('co',(basis+local).astype(np.float32).ravel());k.relative_key=keys.key_blocks[0];f=i/2
        for time,value in [(f-.5,0),(f,1),(f+.5,0)]:k.value=value;k.keyframe_insert(data_path='value',frame=time)
    for fc in keys.animation_data.action.fcurves:
        if 'Axe walk shoulder follow' in fc.data_path:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
sc.frame_set(0);bpy.context.view_layer.update();c=S/'candidate_c.blend';assert not c.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(c),compress=True)
record('manifest_c.json',{**x,'candidate':str(c),'candidate_sha256':sha(c),'previous_candidate_sha256':x['candidate_sha256'],'source_cloth_key_counts':counts,'cloth_follow_maximum_m':maximum,'cloth_follow_support':{n:sorted(v) for n,v in support.items()},'cloth_follow':'Common world-space shoulder rotation field on wrap and upper back mantle; neck/midline/lower-back fade to zero. Added121 half-frame relative corrective keys per cloth; original baked keys/data remain unchanged. Max40mm declared bound.','changed':x['changed']+' Local bounded shoulder-cloth follow on both connected pieces; original lower/back cloak motion retained.'})
print('WALK_C_SAVED',sha(c),'clothmax',maximum,flush=True)
