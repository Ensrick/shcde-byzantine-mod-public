"""Bake only the fitted rigid clasp; keep its face size and reduce excessive depth."""
from pathlib import Path
import bpy,sys,json
import numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[4];W=H/'_work/native_C';W.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'art/cataphract/review/relaxed_idle_r109'))
import native as n
p=n.read(H/'probe.json');fit=n.read(H/'surface_fit.json');assert fit['source_sha256']==p['source_sha256'];path=R/p['source'];assert n.sha(path)==p['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update();ob=bpy.data.objects[p['clasp']];assert not ob.animation_data or not ob.animation_data.action
before=n.protected();states={o.name:n.c.state(o) for o in s.objects};initial={'rotation_mode':ob.rotation_mode,'basis':n.c.matrix(ob.matrix_basis)};ob.rotation_mode='QUATERNION';frames=[];previous=None
for frame,values in zip(fit['frames'],fit['worlds']):
 world=np.array(values);normal=world[:3,2].copy();world[:3,3]-=normal*.004;world[:3,2]*=(1/3)
 s.frame_set(int(frame),subframe=frame%1);bpy.context.view_layer.update();ob.matrix_world=Matrix(world);loc,rot,scale=ob.matrix_basis.decompose()
 if previous is not None and previous.dot(rot)<0:rot.negate()
 previous=rot.copy();ob.location=loc;ob.rotation_quaternion=rot;ob.scale=scale
 for prop in ['location','rotation_quaternion','scale']:ob.keyframe_insert(prop,frame=frame)
 frames.append({'frame':frame,'world':world.tolist()})
action=ob.animation_data.action;action.name='Cataphract_R115_Clasp_Local_Armor_Surface_Only'
for fc in action.fcurves:
 for key in fc.keyframe_points:key.interpolation='LINEAR'
s.frame_set(0);bpy.context.view_layer.update();after=n.protected()
for key,values in before.items():assert all(after[key].get(name)==value for name,value in values.items()),key
assert set(after['actions'])-set(before['actions'])=={action.name};assert states.keys()=={o.name for o in s.objects}
assert all(n.c.state(bpy.data.objects[name])==value for name,value in states.items() if name!=ob.name)
dest=W/'Cataphract_Forward_Flat_Clasp_C.blend';assert not dest.exists();bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
record={'source':p['source'],'source_sha256':p['source_sha256'],'scene':dest.relative_to(R).as_posix(),'scene_sha256':n.sha(dest),'clasp':ob.name,'action':action.name,'source_clasp_state':initial,'source_protected':before,'source_object_states':states,'fit_sha256':n.sha(H/'surface_fit.json'),'expected':frames,'original_face_diameter_m':.064,'new_face_diameter_m':.064,'original_depth_m':.012,'new_depth_m':.004,'mesh_geometry_uv_materials_unchanged':True,'scope':'Only clasp local transform action and depth scale; actual armor surface frame, back seating unchanged from B. Original source actor/cloth/actions/meshes/materials intact. Saved readback/complete visual/author review pending.'}
(H/'candidate_receipt.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8');print('## Clasp native C',record['scene_sha256'],flush=True)
