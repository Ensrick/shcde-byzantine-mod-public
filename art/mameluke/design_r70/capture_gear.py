"""Read approved donor control surfaces and posed bones without builders."""
from pathlib import Path
import json,sys,hashlib
import bpy,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['donor_samples']).parent
assert hashlib.sha256(Path(I['donor']['path']).read_bytes()).hexdigest()==I['donor']['sha256']
bpy.ops.wm.open_mainfile(filepath=I['donor']['path']);s=bpy.context.scene
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];names=I['donor_rider_names']
gear_names=['Cataphract_R6_Front_Quarter_Armor','Cataphract_R7_Hind_Quarter_Armor','Cataphract_R10_Hind_Leather_Hem','Cataphract_R15_Split_Front_Leather_Hem']
tables={};bases={};worlds={};tri={};uv={}
for name in gear_names:
    o=bpy.data.objects[name];kb=o.data.shape_keys.key_blocks
    tables[name]=np.array([[v.co[:] for v in k.data] for k in kb]);bases[name]=tables[name][0]
    tri[name]=np.array([tuple(p.vertices) for p in o.data.polygons],dtype=object)
for o in s.objects:
    if o.type=='MESH':
        for m in o.modifiers:m.show_viewport=False
pose=[];out={n:[] for n in gear_names}
for f in np.arange(1,193.5,.5):
    s.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update()
    pose.append(np.array([rig.pose.bones[n].matrix for n in names]))
    for name in gear_names:
        o=bpy.data.objects[name];values=np.array([k.value for k in o.data.shape_keys.key_blocks])[1:]
        idx=np.flatnonzero(np.abs(values)>1e-9)
        q=bases[name].copy()
        for j in idx:q+=(tables[name][j+1]-bases[name])*values[j]
        mat=np.array(o.matrix_world);out[name].append(q@mat[:3,:3].T+mat[:3,3])
    if f%32==1:print('## donor native cloth/bone capture',f,flush=True)
np.savez_compressed(O/'donor_gear.npz',rider_pose=pose,**out)
(H/'gear_capture.json').write_text(json.dumps({'path':str(O/'donor_gear.npz'),'sha256':hashlib.sha256((O/'donor_gear.npz').read_bytes()).hexdigest(),
    'frames':385,'source_scene_sha256':I['donor']['sha256'],'control_surfaces':{n:len(v) for n,v in bases.items()},
    'method':'Actual baked shape-key mixtures before smoothing/thickness; original source unchanged, pose only viewport-modifier suppression.'},indent=2),encoding='utf-8')
print('## captured',[(n,np.shape(v)) for n,v in out.items()],flush=True)
