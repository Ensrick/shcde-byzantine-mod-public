"""Bounded rigid-prop Z fit at actual half phases; original geometry unchanged."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Vector
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r67'));import bulk_surface
S=json.loads((H/'scene_receipt.json').read_text());O=Path(S['scene']).parent;sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(S['scene'])==S['sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene
parts=[bpy.data.objects[n] for n in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Sabre_Roll_Corrected_R10']]
carrier=bpy.data.objects['Mameluke_R70_Released_Shield_Carrier'];sabre=parts[2]
assert carrier.parent is None and sabre.parent is None
s.frame_set(1);bpy.context.view_layer.update();local={}
for o in parts:
    v,t=bulk_surface.surface(o);v=v[np.unique(t)];m=np.asarray(o.matrix_world.inverted(),dtype=np.float64);local[o.name]=(np.column_stack([v,np.ones(len(v))])@m.T)[:,:3]
def cached(o):
    m=np.asarray(o.matrix_world,dtype=np.float64);return local[o.name]@m[:3,:3].T+m[:3,3]
proof=[]
for f in [1,14,15,32.5,40.5,73,193,233]:
    s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    for o in parts:
        v,t=bulk_surface.surface(o);error=float(np.max(np.abs(v[np.unique(t)]-cached(o))));assert error<3e-6,(f,o.name,error);proof.append({'frame':f,'object':o.name,'max_actual_cache_difference_m':error})
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s.frame_set(1);bpy.context.view_layer.update();pose=np.array([rig.matrix_world@b.matrix for b in rig.pose.bones])
states=[(m,m.show_viewport) for o in s.objects if o.type=='MESH' for m in o.modifiers]
for m,state in states:m.show_viewport=False
bpy.context.view_layer.update();assert np.max(np.abs(pose-np.array([rig.matrix_world@b.matrix for b in rig.pose.bones])))<2e-6
rows=[];tracks={carrier.name:[],sabre.name:[]}
for i in range(465):
    f=1+i/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
    # Original static render surfaces already verified against actual native
    # evaluation before disabling expensive unrelated cosmetic modifiers.
    zshield=min(float(cached(o)[:,2].min()) for o in parts[:2]);zsabre=float(cached(sabre)[:,2].min())
    lift={'shield':max(0,.004-zshield),'sabre':max(0,.004-zsabre)}
    for key,o in [('shield',carrier),('sabre',sabre)]:
        pos=o.location.copy();pos.z+=lift[key];tracks[o.name].append(pos)
    rows.append({'frame':f,'minimum_before_m':{'shield':zshield,'sabre':zsabre},'rigid_z_fit_m':lift})
assert max(max(r['rigid_z_fit_m'].values()) for r in rows)<.03,'A larger floor problem requires re-authoring, not this bounded correction'
for o in [carrier,sabre]:
    for i,pos in enumerate(tracks[o.name]):o.location=pos;o.keyframe_insert('location',frame=1+i/2)
    for fc in o.animation_data.action.fcurves:
        if fc.data_path=='location':
            for k in fc.keyframe_points:k.interpolation='LINEAR'
for m,state in states:m.show_viewport=state
s.frame_set(1);bpy.context.view_layer.update()
out=O/'Mameluke_R70_Ordinary_Death_Sabre_Complete_Kit_Floor_Review.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
(H/'scene_receipt_before_floor_fit.json').write_text(json.dumps(S,indent=2))
S.update(scene=str(out),sha256=sha(out),floor_fit={'input_sha256':S['sha256'],'scope':'Only rigid shield/saber Z at465 actual half phases; no geometry, body, orientation, XY or shader edit','maximum_lift_m':max(max(r['rigid_z_fit_m'].values()) for r in rows),'cache_actual_native_proof':proof,'samples':rows})
(H/'scene_receipt.json').write_text(json.dumps(S,indent=2));print('## bounded native prop floor fit',S['floor_fit']['maximum_lift_m'],flush=True)
