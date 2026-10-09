"""Kit-specific whole guarded arm transition and complete hip-kit floor fit."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
sys.path[:0]=[str(H.parent/'design_r67'),str(R/'art/tools')]
import bulk_surface
B=json.loads((H/'body_receipt.json').read_text());I=json.loads((H/'intake.json').read_text());O=Path(B['scene']).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(B['scene'])==B['sha256']
bpy.ops.wm.open_mainfile(filepath=I['recipient']['path']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ready={b.name:b.matrix_basis.copy() for b in r.pose.bones if b.name.startswith('CAT_R1_ARM_R_')}
assert len(ready)==5
bpy.ops.wm.open_mainfile(filepath=B['scene']);s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sabre=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10']
mount=Matrix(B['sabre_fixed_hand_mount']);motion=np.load(I['donor_samples']);names=I['donor_rider_names']
source={n:motion['rider_basis'][:,names.index(n)] for n in ready}
kit=[o for o in s.objects if not o.hide_render and o.type in ['MESH','CURVE'] and (o.parent==r or any(m.type=='ARMATURE' and m.object==r for m in o.modifiers)) and o.name not in ['Mameluke_Seljuk_Eagle_Shield_R28','Mameluke_Original_Round_VikingShieldHandle_R16','Mameluke_Sabre_Roll_Corrected_R10']]
rows=[]
for f in range(1,194):
    s.frame_set(f);bpy.context.view_layer.update();u=np.clip((f-14)/27,0,1);u=float(u*u*(3-2*u))
    for n in ready:
        b=r.pose.bones[n];a=ready[n].to_euler('XYZ');z=Matrix(source[n][(f-1)*2]).to_euler('XYZ')
        b.rotation_euler=tuple((1-u)*x+u*y for x,y in zip(a,z))
    bpy.context.view_layer.update()
    low=min(float(v[np.unique(t),2].min()) for o in kit for v,t in [bulk_surface.surface(o)] if len(t))
    lift=max(0,.004-low);r.location.z+=lift;bpy.context.view_layer.update()
    sabre.matrix_world=(r.matrix_world@r.pose.bones['hand_r'].matrix)@mount
    for n in ready:r.pose.bones[n].keyframe_insert('rotation_euler',frame=f,group=n)
    r.keyframe_insert('location',frame=f)
    for prop in ['location','rotation_quaternion','scale']:sabre.keyframe_insert(prop,frame=f)
    rows.append({'frame':f,'guarded_right_chain_blend':u,'additional_whole_rider_floor_lift_m':lift})
    if f%32==1:print('## own saber/hip-kit pose fit',f,round(lift,4),flush=True)
for ob in [r,sabre]:
    for fc in ob.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_set(1);bpy.context.view_layer.update()
out=O/'Mameluke_R70_Ordinary_Death_Body_Kit_Fit_DRAFT.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
(H/'body_receipt_before_kit_fit.json').write_text(json.dumps(B,indent=2))
B.update(scene=str(out),sha256=sha(out),kit_fit={'input_sha256':B['sha256'],'ready_right_control_bases':{n:list(map(list,m)) for n,m in ready.items()},'start':14,'end':41,'interpolation':'native bounded XYZ smoothstep blend for all five right controls; fingers unchanged','floor_meshes':[o.name for o in kit],'frames':rows})
(H/'body_receipt.json').write_text(json.dumps(B,indent=2))
print('## separate whole-arm/hip-kit candidate saved',flush=True)
